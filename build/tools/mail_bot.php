<?php
/**
 * Почтовый Telegram-бот для advokat@kulevsky.ru
 * Лежит в ~/tools/mail_bot.php (обновляется через deploy.php из build/tools/mail_bot.php).
 * Запуск по CRON каждую минуту:
 *   * * * * * /opt/php/8.3/bin/php /var/www/u3747666/data/tools/mail_bot.php
 *
 * Настройки в ~/www/kulevsky.ru/config.php:
 *   'mail_bot_token' => '...',          // токен отдельного бота из @BotFather
 *   'tg_chat_id'     => '...',          // ваш Telegram chat_id (уже есть)
 *   'mail_user'      => 'advokat@kulevsky.ru',
 *   'mail_pass'      => '...',          // пароль почтового ящика
 *   'mail_from_name' => 'Адвокат Кулевский К.Ю.',
 */

if (php_sapi_name() !== 'cli') { http_response_code(403); exit; }

$HOME   = dirname(__DIR__);
$TARGET = $HOME . '/www/kulevsky.ru';
$LOG    = $HOME . '/mail_bot.log';

$lockFp = fopen($HOME . '/.mail_bot.lock', 'c');
if (!$lockFp || !flock($lockFp, LOCK_EX | LOCK_NB)) exit(0);

function mlog($m) {
    global $LOG;
    file_put_contents($LOG, date('Y-m-d H:i:s') . ' ' . $m . "\n", FILE_APPEND);
    if (is_file($LOG) && filesize($LOG) > 204800) {
        $lines = @file($LOG, FILE_IGNORE_NEW_LINES);
        if (is_array($lines) && count($lines) > 400) {
            file_put_contents($LOG, implode("\n", array_slice($lines, -400)) . "\n");
        }
    }
}

$cfg = @include $TARGET . '/config.php';
if (!is_array($cfg)) exit(0);

$BOT_TOKEN = trim((string)($cfg['mail_bot_token'] ?? ''));
$CHAT_ID   = (string)($cfg['tg_chat_id'] ?? '');
$MAIL_USER = trim((string)($cfg['mail_user'] ?? 'advokat@kulevsky.ru'));
$MAIL_PASS = (string)($cfg['mail_pass'] ?? '');
$MAIL_NAME = trim((string)($cfg['mail_from_name'] ?? 'Адвокат Кулевский К.Ю.'));
$IMAP_BOX  = (string)($cfg['mail_imap'] ?? '{127.0.0.1:993/imap/ssl/novalidate-cert}INBOX');

if (!$BOT_TOKEN || !$CHAT_ID || !$MAIL_USER || !$MAIL_PASS) exit(0);

/* ================= Telegram helpers ================= */

function tg($method, $params = [], $multipart = false) {
    global $BOT_TOKEN;
    $ch = curl_init("https://api.telegram.org/bot{$BOT_TOKEN}/{$method}");
    $opts = [
        CURLOPT_POST           => true,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT        => 45,
    ];
    if ($multipart) {
        $opts[CURLOPT_POSTFIELDS] = $params;
    } else {
        $opts[CURLOPT_HTTPHEADER] = ['Content-Type: application/json'];
        $opts[CURLOPT_POSTFIELDS] = json_encode($params, JSON_UNESCAPED_UNICODE);
    }
    curl_setopt_array($ch, $opts);
    $r = curl_exec($ch);
    curl_close($ch);
    return json_decode((string)$r, true);
}

function tg_send($text, $extra = []) {
    global $CHAT_ID;
    return tg('sendMessage', array_merge([
        'chat_id'                  => $CHAT_ID,
        'text'                     => $text,
        'disable_web_page_preview' => true,
    ], $extra));
}

function tg_download_file($fileId, $fallbackName = 'file.bin') {
    global $BOT_TOKEN;
    $info = tg('getFile', ['file_id' => $fileId]);
    $path = $info['result']['file_path'] ?? '';
    if (!$path) return null;
    $ch = curl_init("https://api.telegram.org/file/bot{$BOT_TOKEN}/{$path}");
    curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 60]);
    $data = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    if ($code !== 200 || $data === false) return null;
    $name = $fallbackName ?: basename($path);
    return ['name' => $name, 'data' => $data];
}

/* ================= State helpers ================= */

function state_load($file) {
    return is_file($file) ? (json_decode((string)@file_get_contents($file), true) ?: []) : [];
}
function state_save($file, $data) {
    file_put_contents($file, json_encode($data, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
}

$MAP_FILE   = $HOME . '/.mail_bot_map.json';
$DRAFT_FILE = $HOME . '/.mail_bot_draft.json';
$OFF_FILE   = $HOME . '/.mail_bot_offset';
$UID_FILE   = $HOME . '/.mail_bot_uid';
$TMP_DIR    = $HOME . '/.mail_bot_tmp';
if (!is_dir($TMP_DIR)) @mkdir($TMP_DIR, 0700, true);

/* ================= MIME / IMAP helpers ================= */

function decode_hdr($str) {
    if (!$str) return '';
    $out = '';
    foreach (imap_mime_header_decode($str) as $p) {
        $cs = strtolower($p->charset ?: 'utf-8');
        $t = $p->text;
        if ($cs !== 'default' && $cs !== 'utf-8') {
            $conv = @iconv($cs, 'UTF-8//IGNORE', $t);
            if ($conv !== false) $t = $conv;
        }
        $out .= $t;
    }
    return trim($out);
}

function decode_part_data($data, $encoding) {
    if ($encoding === 3) return base64_decode($data);
    if ($encoding === 4) return quoted_printable_decode($data);
    return $data;
}

function get_param($params, $key) {
    if (!is_array($params)) return '';
    foreach ($params as $p) {
        if (strtolower($p->attribute) === $key) return decode_hdr($p->value);
    }
    return '';
}

function parse_parts($imap, $uid, $struct, $partNum = '') {
    $res = ['plain' => '', 'html' => '', 'files' => []];
    if (!empty($struct->parts)) {
        foreach ($struct->parts as $idx => $sub) {
            $num = $partNum === '' ? (string)($idx + 1) : ($partNum . '.' . ($idx + 1));
            $subRes = parse_parts($imap, $uid, $sub, $num);
            if ($subRes['plain']) $res['plain'] .= ($res['plain'] ? "\n" : '') . $subRes['plain'];
            if ($subRes['html'])  $res['html']  .= ($res['html']  ? "\n" : '') . $subRes['html'];
            foreach ($subRes['files'] as $f) $res['files'][] = $f;
        }
        return $res;
    }

    $raw = $partNum === ''
        ? imap_body($imap, $uid, FT_UID | FT_PEEK)
        : imap_fetchbody($imap, $uid, $partNum, FT_UID | FT_PEEK);
    $data = decode_part_data($raw, (int)($struct->encoding ?? 0));

    $filename = get_param($struct->dparameters ?? [], 'filename') ?: get_param($struct->parameters ?? [], 'name');
    $disp = strtolower((string)($struct->disposition ?? ''));
    $subtype = strtolower((string)($struct->subtype ?? ''));

    if ($filename !== '' || $disp === 'attachment') {
        if (strlen($data) > 0 && strlen($data) <= 20 * 1024 * 1024) {
            $res['files'][] = ['name' => $filename ?: ('attachment.' . ($subtype ?: 'bin')), 'data' => $data];
        }
        return $res;
    }

    if ((int)($struct->type ?? 0) === 0) {
        $cs = strtolower(get_param($struct->parameters ?? [], 'charset') ?: 'utf-8');
        if ($cs && $cs !== 'utf-8') {
            $conv = @iconv($cs, 'UTF-8//IGNORE', $data);
            if ($conv !== false) $data = $conv;
        }
        if ($subtype === 'plain') $res['plain'] = trim($data);
        elseif ($subtype === 'html') $res['html'] = trim($data);
    }
    return $res;
}

function html_to_text($html) {
    $html = preg_replace('~<(script|style)\b[^>]*>.*?</\1>~is', '', $html);
    $html = preg_replace('~<(br|p|div|li|tr|h[1-6])\b[^>]*>~i', "\n", $html);
    $txt = html_entity_decode(strip_tags($html), ENT_QUOTES | ENT_HTML5, 'UTF-8');
    $txt = preg_replace("/[ \t]+/", ' ', $txt);
    $txt = preg_replace("/\n{3,}/", "\n\n", $txt);
    return trim($txt);
}

/* ================= Outgoing email (MIME + attachments) ================= */

function encode_mime_hdr($str) {
    return '=?UTF-8?B?' . base64_encode($str) . '?=';
}

function send_email($to, $subject, $text, $attachments = [], $inReplyTo = '') {
    global $MAIL_USER, $MAIL_NAME, $IMAP_BOX, $MAIL_PASS;
    $to = trim(preg_replace('/[\r\n]+/', '', $to));
    if (!filter_var($to, FILTER_VALIDATE_EMAIL)) return [false, 'Некорректный адрес получателя: ' . $to];

    $fromHdr = encode_mime_hdr($MAIL_NAME) . " <{$MAIL_USER}>";
    $subjHdr = encode_mime_hdr($subject ?: '(без темы)');
    $msgId   = '<' . bin2hex(random_bytes(12)) . '@kulevsky.ru>';
    $dateHdr = date('r');

    $headers = [
        "Date: {$dateHdr}",
        "From: {$fromHdr}",
        "Reply-To: {$MAIL_USER}",
        "Message-ID: {$msgId}",
        "MIME-Version: 1.0",
    ];
    if ($inReplyTo) {
        $cleanRef = preg_replace('/[\r\n]+/', '', $inReplyTo);
        $headers[] = "In-Reply-To: {$cleanRef}";
        $headers[] = "References: {$cleanRef}";
    }

    if (empty($attachments)) {
        $headers[] = "Content-Type: text/plain; charset=UTF-8";
        $headers[] = "Content-Transfer-Encoding: base64";
        $body = chunk_split(base64_encode($text));
    } else {
        $bnd = '==Bnd_' . bin2hex(random_bytes(12));
        $headers[] = "Content-Type: multipart/mixed; boundary=\"{$bnd}\"";
        $body  = "--{$bnd}\r\n";
        $body .= "Content-Type: text/plain; charset=UTF-8\r\n";
        $body .= "Content-Transfer-Encoding: base64\r\n\r\n";
        $body .= chunk_split(base64_encode($text ?: 'См. вложения.')) . "\r\n";
        foreach ($attachments as $att) {
            $fname = preg_replace('/[\r\n"]+/', '_', $att['name'] ?? 'file.bin');
            $encName = encode_mime_hdr($fname);
            $rfName  = rawurlencode($fname);
            $mime = 'application/octet-stream';
            if (function_exists('finfo_open')) {
                $fi = finfo_open(FILEINFO_MIME_TYPE);
                if ($fi) { $det = finfo_buffer($fi, $att['data']); if ($det) $mime = $det; finfo_close($fi); }
            }
            $body .= "--{$bnd}\r\n";
            $body .= "Content-Type: {$mime}; name=\"{$encName}\"\r\n";
            $body .= "Content-Transfer-Encoding: base64\r\n";
            $body .= "Content-Disposition: attachment; filename=\"{$encName}\"; filename*=UTF-8''{$rfName}\r\n\r\n";
            $body .= chunk_split(base64_encode($att['data'])) . "\r\n";
        }
        $body .= "--{$bnd}--\r\n";
    }

    $hdrStr = implode("\r\n", $headers);
    $ok = @mail($to, $subjHdr, $body, $hdrStr, "-f {$MAIL_USER}");
    if (!$ok) return [false, 'Сервер не смог отправить письмо через mail()'];

    // Сохранить копию в папку Отправленные (если доступна)
    $rawMsg = "To: {$to}\r\nSubject: {$subjHdr}\r\n{$hdrStr}\r\n\r\n{$body}";
    $imap = @imap_open($IMAP_BOX, $MAIL_USER, $MAIL_PASS, 0, 1);
    if ($imap) {
        $base = preg_replace('~}[^}]+$~', '}', $IMAP_BOX);
        foreach (['INBOX.Sent', 'Sent'] as $sentBox) {
            if (@imap_append($imap, $base . $sentBox, $rawMsg, "\\Seen")) break;
        }
        imap_close($imap);
    }
    return [true, ''];
}

/* ================= 1. Проверка входящих писем (IMAP -> Telegram) ================= */

function check_inbox() {
    global $IMAP_BOX, $MAIL_USER, $MAIL_PASS, $UID_FILE, $MAP_FILE, $TMP_DIR, $CHAT_ID;
    $imap = @imap_open($IMAP_BOX, $MAIL_USER, $MAIL_PASS, 0, 1);
    if (!$imap) {
        mlog('IMAP error: ' . (imap_last_error() ?: 'connection failed'));
        return;
    }

    $uids = imap_search($imap, 'ALL', SE_UID) ?: [];
    sort($uids, SORT_NUMERIC);

    if (!is_file($UID_FILE)) {
        $last = $uids ? end($uids) : 0;
        file_put_contents($UID_FILE, (string)$last);
        imap_close($imap);
        return;
    }

    $lastUid = (int)@file_get_contents($UID_FILE);
    $newUids = array_values(array_filter($uids, fn($u) => $u > $lastUid));
    if (!$newUids) {
        imap_close($imap);
        return;
    }

    $map = state_load($MAP_FILE);
    foreach (array_slice($newUids, 0, 15) as $uid) {
        $ov = imap_fetch_overview($imap, (string)$uid, FT_UID)[0] ?? null;
        if (!$ov) continue;

        $hdr = imap_headerinfo($imap, imap_msgno($imap, $uid));
        $fromEmail = '';
        $fromName  = '';
        if (!empty($hdr->reply_to[0]->mailbox) && !empty($hdr->reply_to[0]->host)) {
            $fromEmail = $hdr->reply_to[0]->mailbox . '@' . $hdr->reply_to[0]->host;
        } elseif (!empty($hdr->from[0]->mailbox) && !empty($hdr->from[0]->host)) {
            $fromEmail = $hdr->from[0]->mailbox . '@' . $hdr->from[0]->host;
        }
        if (!empty($hdr->from[0]->personal)) $fromName = decode_hdr($hdr->from[0]->personal);

        $subj   = decode_hdr($ov->subject ?? '') ?: '(без темы)';
        $msgId  = trim((string)($ov->message_id ?? ''));
        $struct = imap_fetchstructure($imap, $uid, FT_UID);
        $parsed = parse_parts($imap, $uid, $struct);
        $body   = $parsed['plain'] ?: ($parsed['html'] ? html_to_text($parsed['html']) : '(пустое письмо)');
        if (mb_strlen($body, 'UTF-8') > 3300) {
            $body = mb_substr($body, 0, 3300, 'UTF-8') . "\n…(обрезано)";
        }

        $fromLine = $fromName ? "{$fromName} <{$fromEmail}>" : $fromEmail;
        $filesNote = count($parsed['files']) ? ("\n📎 Вложений: " . count($parsed['files'])) : '';
        $tgText = "📩 Новое письмо\n"
                . "От: {$fromLine}\n"
                . "Тема: {$subj}{$filesNote}\n\n"
                . $body;

        $sent = tg_send($tgText, [
            'reply_markup' => ['inline_keyboard' => [[
                ['text' => '↩ Ответить (с файлами)', 'callback_data' => "reply:{$uid}"]
            ]]]
        ]);
        $tgMsgId = $sent['result']['message_id'] ?? null;

        if ($tgMsgId) {
            $entry = ['to' => $fromEmail, 'subject' => $subj, 'msg_id' => $msgId, 'uid' => $uid];
            $map[(string)$tgMsgId] = $entry;
            $map["uid:{$uid}"] = $entry;

            foreach ($parsed['files'] as $f) {
                $tmp = $TMP_DIR . '/in_' . bin2hex(random_bytes(6)) . '_' . preg_replace('/[^a-zA-Z0-9._-]/', '_', $f['name']);
                file_put_contents($tmp, $f['data']);
                $cf = new CURLFile($tmp, 'application/octet-stream', $f['name']);
                tg('sendDocument', [
                    'chat_id'             => $CHAT_ID,
                    'reply_to_message_id' => $tgMsgId,
                    'document'            => $cf,
                    'caption'             => $f['name'],
                ], true);
                @unlink($tmp);
            }
        }
        $lastUid = max($lastUid, (int)$uid);
        file_put_contents($UID_FILE, (string)$lastUid);
        mlog("Входящее UID={$uid} от {$fromEmail}");
    }

    if (count($map) > 600) $map = array_slice($map, -400, null, true);
    state_save($MAP_FILE, $map);
    imap_close($imap);
}

/* ================= 2. Команды и ответы из Telegram -> Email ================= */

function extract_tg_file($msg) {
    if (!empty($msg['document']['file_id'])) {
        return [$msg['document']['file_id'], $msg['document']['file_name'] ?? 'document.bin'];
    }
    if (!empty($msg['photo'])) {
        $p = end($msg['photo']);
        return [$p['file_id'], 'photo_' . date('Ymd_His') . '.jpg'];
    }
    if (!empty($msg['video']['file_id'])) {
        return [$msg['video']['file_id'], $msg['video']['file_name'] ?? 'video.mp4'];
    }
    if (!empty($msg['audio']['file_id'])) {
        return [$msg['audio']['file_id'], $msg['audio']['file_name'] ?? 'audio.mp3'];
    }
    if (!empty($msg['voice']['file_id'])) {
        return [$msg['voice']['file_id'], 'voice_' . date('Ymd_His') . '.ogg'];
    }
    return null;
}

function draft_keyboard() {
    return ['inline_keyboard' => [[
        ['text' => '📤 Отправить письмо', 'callback_data' => 'draft:send'],
        ['text' => '✖ Отмена', 'callback_data' => 'draft:cancel'],
    ]]];
}

function clear_draft($draft) {
    global $DRAFT_FILE;
    foreach ($draft['files'] ?? [] as $f) @unlink($f['path']);
    @unlink($DRAFT_FILE);
}

function send_draft_now() {
    global $DRAFT_FILE;
    $d = state_load($DRAFT_FILE);
    if (empty($d['to'])) {
        tg_send('Нет активного черновика. Нажмите «↩ Ответить» под письмом или напишите /mail адрес | Тема');
        return;
    }
    $atts = [];
    foreach ($d['files'] ?? [] as $f) {
        if (is_file($f['path'])) $atts[] = ['name' => $f['name'], 'data' => file_get_contents($f['path'])];
    }
    $text = trim(implode("\n\n", $d['texts'] ?? []));
    if ($text === '' && empty($atts)) {
        tg_send('Черновик пустой — напишите текст или прикрепите файл перед отправкой.');
        return;
    }
    [$ok, $err] = send_email($d['to'], $d['subject'] ?? '', $text, $atts, $d['in_reply_to'] ?? '');
    if ($ok) {
        $n = count($atts);
        tg_send("✅ Письмо отправлено\nКому: {$d['to']}\nТема: {$d['subject']}" . ($n ? "\n📎 Вложений: {$n}" : ''));
        mlog("Отправлено на {$d['to']} (вложений: {$n})");
        clear_draft($d);
    } else {
        tg_send("⚠️ Не удалось отправить письмо: {$err}");
    }
}

function process_telegram() {
    global $OFF_FILE, $CHAT_ID, $MAP_FILE, $DRAFT_FILE, $TMP_DIR;
    $off = (int)@file_get_contents($OFF_FILE);
    $r = tg('getUpdates', ['offset' => $off + 1, 'timeout' => 0, 'allowed_updates' => ['message', 'callback_query']]);
    if (empty($r['ok']) || empty($r['result'])) return;

    $map = state_load($MAP_FILE);
    foreach ($r['result'] as $u) {
        file_put_contents($OFF_FILE, (string)$u['update_id']);

        // Inline-кнопки
        if (!empty($u['callback_query'])) {
            $q = $u['callback_query'];
            if ((string)($q['from']['id'] ?? '') !== $CHAT_ID) {
                tg('answerCallbackQuery', ['callback_query_id' => $q['id'], 'text' => 'Нет доступа']);
                continue;
            }
            $data = (string)($q['data'] ?? '');
            tg('answerCallbackQuery', ['callback_query_id' => $q['id']]);
            if (strpos($data, 'reply:') === 0) {
                $uid = substr($data, 6);
                $item = $map["uid:{$uid}"] ?? null;
                if (!$item) { tg_send('Письмо не найдено в истории бота.'); continue; }
                clear_draft(state_load($DRAFT_FILE));
                $subj = stripos($item['subject'], 'Re:') === 0 ? $item['subject'] : ('Re: ' . $item['subject']);
                state_save($DRAFT_FILE, ['to' => $item['to'], 'subject' => $subj, 'in_reply_to' => $item['msg_id'] ?? '', 'texts' => [], 'files' => []]);
                tg_send("✏️ Черновик ответа открыт\nКому: {$item['to']}\nТема: {$subj}\n\nОтправьте текст и любые файлы (можно несколькими сообщениями), затем нажмите «📤 Отправить письмо».", ['reply_markup' => draft_keyboard()]);
            } elseif ($data === 'draft:send') {
                send_draft_now();
            } elseif ($data === 'draft:cancel') {
                clear_draft(state_load($DRAFT_FILE));
                tg_send('✖ Черновик отменён.');
            }
            continue;
        }

        $msg = $u['message'] ?? null;
        if (!$msg || (string)($msg['chat']['id'] ?? '') !== $CHAT_ID) continue;

        $text = trim((string)($msg['text'] ?? $msg['caption'] ?? ''));
        $fileInfo = extract_tg_file($msg);

        // /start или /help
        if ($text === '/start' || $text === '/help') {
            tg_send(
                "📬 Почтовый бот advokat@kulevsky.ru\n\n"
                . "• Все новые входящие письма приходят сюда автоматически вместе с вложениями.\n"
                . "• Быстрый ответ: просто сделайте Reply (Ответить) на любое письмо (текст и/или файл).\n"
                . "• Ответ с несколькими файлами: нажмите кнопку «↩ Ответить (с файлами)» под письмом.\n"
                . "• Новое письмо кому угодно:\n"
                . "  /mail адрес@domain.ru | Тема письма\n"
                . "  (или сразу с текстом: /mail адрес@domain.ru | Тема | Текст)\n"
                . "• /send — отправить черновик, /cancel — отменить черновик."
            );
            continue;
        }

        if ($text === '/send') { send_draft_now(); continue; }
        if ($text === '/cancel') { clear_draft(state_load($DRAFT_FILE)); tg_send('✖ Черновик отменён.'); continue; }

        // Команда /mail или /new
        if (preg_match('~^/(?:mail|new)\s+(.+)$~su', $text, $mm)) {
            $parts = array_map('trim', explode('|', $mm[1], 3));
            $to   = $parts[0] ?? '';
            $subj = $parts[1] ?? '(без темы)';
            $body = $parts[2] ?? '';
            if (!filter_var($to, FILTER_VALIDATE_EMAIL)) {
                tg_send("Укажите корректный e-mail:\n/mail client@example.ru | Тема письма");
                continue;
            }
            // Если сразу передан текст или файл — отправляем мгновенно
            if ($body !== '' || $fileInfo) {
                $atts = [];
                if ($fileInfo) {
                    $dl = tg_download_file($fileInfo[0], $fileInfo[1]);
                    if ($dl) $atts[] = $dl;
                }
                [$ok, $err] = send_email($to, $subj, $body, $atts);
                tg_send($ok
                    ? ("✅ Письмо отправлено\nКому: {$to}\nТема: {$subj}" . (count($atts) ? "\n📎 Вложений: " . count($atts) : ''))
                    : ("⚠️ Ошибка отправки: {$err}")
                );
                if ($ok) mlog("Отправлено (/mail) на {$to}");
                continue;
            }
            // Иначе открываем черновик для набора текста и файлов
            clear_draft(state_load($DRAFT_FILE));
            state_save($DRAFT_FILE, ['to' => $to, 'subject' => $subj, 'in_reply_to' => '', 'texts' => [], 'files' => []]);
            tg_send("✏️ Черновик нового письма\nКому: {$to}\nТема: {$subj}\n\nОтправьте текст и нужные файлы, затем нажмите «📤 Отправить письмо».", ['reply_markup' => draft_keyboard()]);
            continue;
        }

        // Быстрый ответ через Reply на входящее письмо
        $replyToId = (string)($msg['reply_to_message']['message_id'] ?? '');
        if ($replyToId && isset($map[$replyToId])) {
            $item = $map[$replyToId];
            $subj = stripos($item['subject'], 'Re:') === 0 ? $item['subject'] : ('Re: ' . $item['subject']);
            $atts = [];
            if ($fileInfo) {
                $dl = tg_download_file($fileInfo[0], $fileInfo[1]);
                if ($dl) $atts[] = $dl;
            }
            [$ok, $err] = send_email($item['to'], $subj, $text, $atts, $item['msg_id'] ?? '');
            tg_send($ok
                ? ("✅ Ответ отправлен\nКому: {$item['to']}\nТема: {$subj}" . (count($atts) ? "\n📎 Вложений: " . count($atts) : ''))
                : ("⚠️ Ошибка отправки: {$err}")
            );
            if ($ok) mlog("Ответ (Reply) на {$item['to']}");
            continue;
        }

        // Добавление текста/файлов в активный черновик
        $draft = state_load($DRAFT_FILE);
        if (!empty($draft['to'])) {
            $added = [];
            if ($text !== '') { $draft['texts'][] = $text; $added[] = 'текст'; }
            if ($fileInfo) {
                $dl = tg_download_file($fileInfo[0], $fileInfo[1]);
                if ($dl) {
                    $p = $TMP_DIR . '/out_' . bin2hex(random_bytes(6)) . '_' . preg_replace('/[^a-zA-Z0-9._-]/', '_', $dl['name']);
                    file_put_contents($p, $dl['data']);
                    $draft['files'][] = ['name' => $dl['name'], 'path' => $p];
                    $added[] = 'файл «' . $dl['name'] . '»';
                }
            }
            state_save($DRAFT_FILE, $draft);
            $fc = count($draft['files']);
            tg_send("➕ Добавлено в черновик (" . implode(', ', $added) . "). Вложений: {$fc}.", ['reply_markup' => draft_keyboard()]);
        } else {
            tg_send("Чтобы написать письмо, используйте:\n/mail адрес@domain.ru | Тема письма\nИли ответьте (Reply) на любое входящее письмо.");
        }
    }
}

check_inbox();
process_telegram();
