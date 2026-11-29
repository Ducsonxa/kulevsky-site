<?php
/**
 * Автообновление kulevsky.ru из GitHub.
 * Лежит ВНЕ папки сайта (~/deploy.php), запускается по CRON: php ~/deploy.php
 * Берёт папку site/ из репозитория и раскладывает в ~/www/kulevsky.ru.
 * config.php на сервере никогда не перезаписывается.
 */
$REPO   = 'Ducsonxa/kulevsky-site';
$BRANCH = 'main';
$HOME   = __DIR__;
$TARGET = $HOME . '/www/kulevsky.ru';
$STATE  = $HOME . '/.deploy_sha';
$LOG    = $HOME . '/deploy.log';
$SKIP   = ['config.php'];

function logmsg($m) { global $LOG; file_put_contents($LOG, date('Y-m-d H:i:s') . ' ' . $m . "\n", FILE_APPEND); }
function http_get($url, $file = null) {
    $ch = curl_init($url);
    $opts = [CURLOPT_FOLLOWLOCATION => true, CURLOPT_TIMEOUT => 120, CURLOPT_USERAGENT => 'kulevsky-deploy',
             CURLOPT_HTTPHEADER => ['Accept: application/vnd.github+json']];
    // с ключом GitHub лимит запросов 5000/час вместо 60 (проверка идёт каждую минуту)
    $c = cfg(); if (!empty($c['gh_token']) && strpos($url, 'https://api.github.com/') === 0) $opts[CURLOPT_HTTPHEADER][] = 'Authorization: Bearer ' . $c['gh_token'];
    if ($file) { $fh = fopen($file, 'w'); $opts[CURLOPT_FILE] = $fh; } else { $opts[CURLOPT_RETURNTRANSFER] = true; }
    curl_setopt_array($ch, $opts);
    $res = curl_exec($ch); $code = curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
    if (isset($fh)) fclose($fh);
    return [$code, $res];
}

// Не запускать из браузера
if (php_sapi_name() !== 'cli') { http_response_code(403); exit; }

/* ================= Черновики: уведомление и одобрение через Telegram-бот =================
 * Ветки draft/* (черновики статей и фото, их готовят запланированные задачи Claude)
 * → сообщение в бот с кнопками «Опубликовать» / «Отклонить».
 * «Опубликовать» сливает ветку в main через GitHub API (нужен ключ gh_token в config.php),
 * дальше сайт обновляется этим же скриптом. Нажатия принимаются только из чата tg_chat_id.
 */
function cfg() { global $TARGET; static $c = null; if ($c === null) { $c = @include $TARGET . '/config.php'; if (!is_array($c)) $c = []; } return $c; }
function tg($method, $params) {
    $c = cfg(); if (empty($c['tg_token'])) return null;
    $ch = curl_init('https://api.telegram.org/bot' . $c['tg_token'] . '/' . $method);
    curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 20,
        CURLOPT_HTTPHEADER => ['Content-Type: application/json'], CURLOPT_POSTFIELDS => json_encode($params, JSON_UNESCAPED_UNICODE)]);
    $r = curl_exec($ch); curl_close($ch);
    return json_decode($r, true);
}
function gh($method, $path, $data = null) {
    global $REPO; $c = cfg();
    $h = ['Accept: application/vnd.github+json', 'User-Agent: kulevsky-deploy'];
    if (!empty($c['gh_token'])) $h[] = 'Authorization: Bearer ' . $c['gh_token'];
    $ch = curl_init("https://api.github.com/repos/$REPO$path");
    $o = [CURLOPT_CUSTOMREQUEST => $method, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 30, CURLOPT_HTTPHEADER => $h];
    if ($data !== null) $o[CURLOPT_POSTFIELDS] = json_encode($data);
    curl_setopt_array($ch, $o);
    $r = curl_exec($ch); $code = curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
    return [$code, json_decode($r, true)];
}
function drafts_load() { global $HOME; $f = $HOME . '/.drafts.json'; return is_file($f) ? (json_decode(file_get_contents($f), true) ?: []) : []; }
function drafts_save($d) { global $HOME; file_put_contents($HOME . '/.drafts.json', json_encode($d, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)); }

function drafts_notify() {
    $c = cfg(); if (empty($c['tg_token']) || empty($c['tg_chat_id'])) return;
    [$code, $branches] = gh('GET', '/branches?per_page=100');
    if ($code !== 200 || !is_array($branches)) return;
    $d = drafts_load();
    foreach ($branches as $b) {
        $name = $b['name'] ?? ''; $sha = $b['commit']['sha'] ?? '';
        if (strpos($name, 'draft/') !== 0 || !$sha) continue;
        $id = substr(md5($name), 0, 10);
        if (isset($d[$id]) && ($d[$id]['sha'] ?? '') === $sha) continue;   // уже сообщали об этой версии
        [, $cm] = gh('GET', "/commits/$sha");
        $msg = $cm['commit']['message'] ?? '';
        $title = trim(strtok($msg, "\n"));
        preg_match('~https://claude\.ai/\S+~', $msg, $m);
        $kind = strpos($name, 'draft/photos-') === 0 ? 'Новые фото из Instagram' : 'Черновик статьи';
        $text = "kulevsky.ru — $kind\n" . ($title ? "«{$title}»\n" : '') .
                (isset($m[0]) ? "\nПосмотреть или попросить правки: {$m[0]}\n" : '') .
                "\nОпубликовать на сайте?";
        $r = tg('sendMessage', ['chat_id' => $c['tg_chat_id'], 'text' => $text, 'disable_web_page_preview' => true,
            'reply_markup' => ['inline_keyboard' => [[['text' => '✅ Опубликовать', 'callback_data' => "ok:$id"], ['text' => '✖ Отклонить', 'callback_data' => "no:$id"]]]]]);
        if (!empty($r['ok'])) { $d[$id] = ['branch' => $name, 'sha' => $sha, 'text' => $text, 'msg' => $r['result']['message_id']]; logmsg("уведомление: $name"); }
    }
    drafts_save($d);
}

function drafts_answers() {
    global $HOME, $REPO;
    $c = cfg(); if (empty($c['tg_token']) || empty($c['tg_chat_id'])) return;
    $offFile = $HOME . '/.tg_offset'; $off = (int)@file_get_contents($offFile);
    $r = tg('getUpdates', ['offset' => $off + 1, 'timeout' => 0, 'allowed_updates' => ['callback_query']]);
    if (empty($r['ok'])) return;
    $d = drafts_load();
    foreach ($r['result'] as $u) {
        file_put_contents($offFile, $u['update_id']);
        $q = $u['callback_query'] ?? null; if (!$q) continue;
        if ((string)($q['from']['id'] ?? '') !== (string)$c['tg_chat_id']) { tg('answerCallbackQuery', ['callback_query_id' => $q['id'], 'text' => 'Нет доступа']); continue; }
        [$act, $id] = array_pad(explode(':', $q['data'] ?? '', 2), 2, '');
        $item = $d[$id] ?? null;
        if (!$item) { tg('answerCallbackQuery', ['callback_query_id' => $q['id'], 'text' => 'Черновик уже обработан']); continue; }
        if (empty($c['gh_token'])) { tg('answerCallbackQuery', ['callback_query_id' => $q['id'], 'text' => 'На сервере не задан ключ GitHub (gh_token в config.php)', 'show_alert' => true]); continue; }
        $br = $item['branch'];
        if ($act === 'ok') {
            [$code] = gh('POST', '/merges', ['base' => 'main', 'head' => $br, 'commit_message' => "Опубликовано из Telegram: $br"]);
            if ($code === 201 || $code === 204) { gh('DELETE', '/git/refs/heads/' . $br); $res = '✅ Опубликовано. На сайте появится в течение 5 минут.'; unset($d[$id]); logmsg("опубликовано: $br"); }
            elseif ($code === 409) { $res = '⚠️ Не получилось: сайт изменился после подготовки черновика. Напишите в чате Claude «пересобери и публикуй».'; }
            else { $res = "⚠️ GitHub ответил HTTP $code, черновик не опубликован."; }
        } else {
            gh('DELETE', '/git/refs/heads/' . $br); $res = '✖ Отклонено, черновик удалён.'; unset($d[$id]); logmsg("отклонено: $br");
        }
        tg('answerCallbackQuery', ['callback_query_id' => $q['id']]);
        tg('editMessageText', ['chat_id' => $c['tg_chat_id'], 'message_id' => $item['msg'], 'text' => $item['text'] . "\n\n" . $res, 'disable_web_page_preview' => true]);
    }
    drafts_save($d);
}

drafts_answers();   // сначала нажатия: одобренное сразу выкладывается ниже в этом же запуске
drafts_notify();

[$code, $body] = http_get("https://api.github.com/repos/$REPO/commits/$BRANCH");
if ($code !== 200) { logmsg("GitHub API: HTTP $code"); exit(1); }
$sha = json_decode($body, true)['sha'] ?? '';
if (!$sha) { logmsg('нет sha'); exit(1); }
$prev = @trim(file_get_contents($STATE));
if ($prev === $sha && !in_array('--force', $argv ?? [])) exit(0);

$zipFile = sys_get_temp_dir() . "/kulevsky-$sha.zip";
[$code] = http_get("https://codeload.github.com/$REPO/zip/$sha", $zipFile);
if ($code !== 200) { logmsg("скачивание архива: HTTP $code"); @unlink($zipFile); exit(1); }

$zip = new ZipArchive();
if ($zip->open($zipFile) !== true) { logmsg('архив не открылся'); exit(1); }
$n = 0;
for ($i = 0; $i < $zip->numFiles; $i++) {
    $name = $zip->getNameIndex($i);
    $pos = strpos($name, '/site/');
    if ($pos === false) continue;
    $rel = substr($name, $pos + 6);
    if ($rel === '' || substr($rel, -1) === '/') continue;
    if (strpos($rel, '..') !== false) continue;
    if (in_array($rel, $SKIP, true)) continue;
    $dest = $TARGET . '/' . $rel;
    if (!is_dir(dirname($dest))) mkdir(dirname($dest), 0755, true);
    file_put_contents($dest . '.tmp', $zip->getFromIndex($i));
    rename($dest . '.tmp', $dest);
    @chmod($dest, 0644);
    $n++;
}
// deploy.php обновляет сам себя из build/deploy.php репозитория
for ($i = 0; $i < $zip->numFiles; $i++) {
    $nm = $zip->getNameIndex($i);
    if (substr($nm, -17) === '/build/deploy.php') {
        $self = $zip->getFromIndex($i);
        if ($self && strpos($self, 'drafts_answers') !== false && $self !== file_get_contents(__FILE__)) { file_put_contents(__FILE__ . '.tmp', $self); rename(__FILE__ . '.tmp', __FILE__); logmsg('deploy.php обновлён из репозитория'); }
        break;
    }
}
$zip->close();
@unlink($zipFile);
file_put_contents($STATE, $sha);
logmsg("обновлено до " . substr($sha, 0, 7) . ", файлов: $n");
