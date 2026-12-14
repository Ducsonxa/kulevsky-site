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

function logmsg($m) {
    global $LOG;
    file_put_contents($LOG, date('Y-m-d H:i:s') . ' ' . $m . "\n", FILE_APPEND);
    if (is_file($LOG) && filesize($LOG) > 204800) {
        $lines = @file($LOG, FILE_IGNORE_NEW_LINES);
        if (is_array($lines) && count($lines) > 500) {
            file_put_contents($LOG, implode("\n", array_slice($lines, -500)) . "\n");
        }
    }
}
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

// Защита от наложения запусков CRON
$lockFp = fopen($HOME . '/.deploy.lock', 'c');
if (!$lockFp || !flock($lockFp, LOCK_EX | LOCK_NB)) exit(0);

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

/* ================= Еженедельная сводка посещаемости в Telegram =================
 * По понедельникам после 10:00 МСК (один раз за неделю) или вручную: php deploy.php report
 * Источники: журнал сервера (все посетители), Яндекс Метрика (если в config.php есть ym_token),
 * счётчик заявок ~/.leads.log (send.php пишет туда только дату, без данных людей).
 */
function fmt_n($n) { return number_format((float)$n, 0, ',', ' '); }
function delta($a, $b) { if (!$b) return ''; $p = round(($a - $b) / $b * 100); return ' (' . ($p >= 0 ? '+' : '') . $p . '%)'; }

function log_stats($from, $to) {
    global $HOME;
    $files = array_merge(glob($HOME . '/logs/*kulevsky*access*') ?: [], glob($HOME . '/logs/*/*kulevsky*access*') ?: []);
    $vis = []; $pv = 0; $refs = []; $pages = []; $hasAsset = []; $hits = [];
    $bot = '~bot|spider|crawl|slurp|curl|wget|python|go-http|java/|php/|monitor|preview|headless|lighthouse|scan|http-client|okhttp|axios|whatsapp|telegram|vkshare|facebookexternalhit|facebot|claude-web|anthropic|openai|perplexity|bytespider|scrapy|node-fetch|undici|libwww|lwp-|zgrab|censys|ahrefs|semrush|mj12|petal|dataprovider|netcraft|uptimerobot|pingdom|statuscake|playwright|puppeteer|selenium~i';
    foreach ($files as $f) {
        if (filemtime($f) < $from) continue;
        $h = substr($f, -3) === '.gz' ? @gzopen($f, 'r') : @fopen($f, 'r'); if (!$h) continue;
        $gz = substr($f, -3) === '.gz';
        while (($line = $gz ? gzgets($h) : fgets($h)) !== false) {
            if (!preg_match('~^(\S+) \S+ \S+ \[([^\]]+)\] "GET (\S+) [^"]*" (\d{3}) \S+ "([^"]*)" "([^"]*)"~', $line, $m)) continue;
            [, $ip, $dt, $path, $st, $ref, $ua] = $m;
            if (($st !== '200' && $st !== '304') || $ua === '' || $ua === '-' || strpos($ua, 'Mozilla/') !== 0 || preg_match($bot, $ua)) continue;
            $t = strtotime(str_replace('/', ' ', preg_replace('~:~', ' ', $dt, 1)));
            if ($t === false || $t < $from || $t >= $to) continue;
            $p = strtok($path, '?');
            if (strpos($p, '/assets/') === 0 || $p === '/favicon.ico' || $p === '/site.webmanifest') {
                $hasAsset[$ip] = true;
                continue;
            }
            if ($st !== '200' || $p === '/404.html' || !preg_match('~(/|\.html)$~', $p)) continue;
            $hits[] = [$ip, $ua, $p, $ref];
        }
        $gz ? gzclose($h) : fclose($h);
    }
    foreach ($hits as [$ip, $ua, $p, $ref]) {
        if (empty($hasAsset[$ip])) continue;
        $pv++; $vis[$ip . '|' . $ua] = 1; $pages[$p] = ($pages[$p] ?? 0) + 1;
        $host = parse_url($ref, PHP_URL_HOST);
        if ($host && stripos($host, 'kulevsky.ru') === false) { $host = preg_replace('~^www\.~', '', $host); $refs[$host] = ($refs[$host] ?? 0) + 1; }
    }
    arsort($refs); arsort($pages);
    return ['visitors' => count($vis), 'pageviews' => $pv, 'refs' => array_slice($refs, 0, 5, true), 'pages' => array_slice($pages, 0, 5, true), 'files' => count($files)];
}

function ym($params) {
    $c = cfg(); if (empty($c['ym_token'])) return null;
    $url = 'https://api-metrika.yandex.net/stat/v1/data?' . http_build_query($params + ['ids' => $c['ym_counter'] ?? 96344937, 'accuracy' => 'full', 'lang' => 'ru']);
    $ch = curl_init($url);
    curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 30, CURLOPT_HTTPHEADER => ['Authorization: OAuth ' . $c['ym_token']]]);
    $r = json_decode(curl_exec($ch), true); $code = curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
    return $code === 200 ? $r : ['error' => $code];
}

function leads($from, $to, &$by = null) {
    global $HOME; $n = 0; $by = []; $urg = 0;
    foreach (@file($HOME . '/.leads.log', FILE_IGNORE_NEW_LINES) ?: [] as $l) {
        $p = explode('|', trim($l)); $t = strtotime($p[0]);
        if ($t === false || $t < $from || $t >= $to) continue;
        $n++; $sit = trim($p[1] ?? '') ?: '—'; $by[$sit] = ($by[$sit] ?? 0) + 1; if (!empty($p[2])) $urg++;
    }
    arsort($by); if ($urg) $by['из них срочных'] = $urg;
    return $n;
}

function weekly_report($force = false) {
    global $HOME;
    $tz = new DateTimeZone('Europe/Moscow'); $now = new DateTime('now', $tz);
    $mark = $HOME . '/.report_week'; $week = $now->format('o-W');
    if (!$force) {
        if ($now->format('N') !== '1' || (int)$now->format('G') < 10) return;
        if (@file_get_contents($mark) === $week) return;
    }
    $c = cfg(); if (empty($c['tg_token']) || empty($c['tg_chat_id'])) return;
    $end = (clone $now)->modify('monday this week')->setTime(0, 0); if ($force && $now->format('N') !== '1') $end = (clone $now)->setTime(0, 0);
    $start = (clone $end)->modify('-7 days'); $prev = (clone $start)->modify('-7 days');
    $a = log_stats($start->getTimestamp(), $end->getTimestamp());
    $b = log_stats($prev->getTimestamp(), $start->getTimestamp());
    $L = []; $mon = ['', 'января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'];
    $last = (clone $end)->modify('-1 day');
    $L[] = '📊 kulevsky.ru — неделя ' . $start->format('j') . ' ' . $mon[(int)$start->format('n')] . ' — ' . $last->format('j') . ' ' . $mon[(int)$last->format('n')];
    $L[] = '';
    $la = leads($start->getTimestamp(), $end->getTimestamp(), $byA); $lb = leads($prev->getTimestamp(), $start->getTimestamp());
    $L[] = '📨 Заявки с сайта: ' . $la . ($lb || $la ? ' (неделей раньше: ' . $lb . ')' : '');
    foreach ($byA as $k => $v) if ($k !== '—') $L[] = '   • ' . $k . ' — ' . $v;
    if ($a['files']) {
        $L[] = '👥 Посетители (по журналу сервера): ' . fmt_n($a['visitors']) . delta($a['visitors'], $b['visitors']);
        $L[] = '📄 Просмотры страниц: ' . fmt_n($a['pageviews']) . delta($a['pageviews'], $b['pageviews']);
    } else {
        $L[] = '👥 Журнал сервера не найден — посетители не посчитаны.';
    }
    $ds = ['date1' => $start->format('Y-m-d'), 'date2' => $last->format('Y-m-d')];
    $t = ym($ds + ['metrics' => 'ym:s:visits,ym:s:users,ym:s:bounceRate,ym:s:avgVisitDurationSeconds']);
    if ($t === null) {
        $L[] = ''; $L[] = 'ℹ️ Яндекс Метрика не подключена к сводке (нет ym_token в config.php).';
    } elseif (isset($t['error'])) {
        $L[] = ''; $L[] = '⚠️ Яндекс Метрика ответила ошибкой ' . $t['error'] . ' — возможно, ключ устарел.';
    } else {
        $tt = $t['totals'] ?? [0, 0, 0, 0];
        $L[] = '';
        $L[] = 'Яндекс Метрика (только согласившиеся на cookie):';
        $L[] = '• визиты ' . fmt_n($tt[0]) . ', посетители ' . fmt_n($tt[1]) . ', отказы ' . round($tt[2]) . '%, среднее время ' . gmdate('i:s', (int)$tt[3]);
        $src = ym($ds + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:lastTrafficSource', 'sort' => '-ym:s:visits', 'limit' => 6]);
        if (!empty($src['data'])) { $p = []; foreach ($src['data'] as $r) $p[] = mb_strtolower($r['dimensions'][0]['name']) . ' ' . fmt_n($r['metrics'][0]); $L[] = '• источники: ' . implode(', ', $p); }
        $dev = ym($ds + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:deviceCategory', 'sort' => '-ym:s:visits']);
        if (!empty($dev['data'])) { $sum = array_sum(array_map(fn($r) => $r['metrics'][0], $dev['data'])) ?: 1; $p = []; foreach ($dev['data'] as $r) $p[] = mb_strtolower($r['dimensions'][0]['name']) . ' ' . round($r['metrics'][0] / $sum * 100) . '%'; $L[] = '• устройства: ' . implode(', ', $p); }
        $q = ym($ds + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:lastSearchPhrase', 'sort' => '-ym:s:visits', 'limit' => 7]);
        $qs = []; foreach ($q['data'] ?? [] as $r) { $n = $r['dimensions'][0]['name'] ?? ''; if ($n) $qs[] = '«' . $n . '» — ' . fmt_n($r['metrics'][0]); }
        if ($qs) { $L[] = ''; $L[] = '🔎 Поисковые запросы:'; foreach ($qs as $x) $L[] = '• ' . $x; }
        // параметры визитов: калькулятор и форма
        $pr = ym($ds + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:paramsLevel1,ym:s:paramsLevel2,ym:s:paramsLevel3', 'sort' => '-ym:s:visits', 'limit' => 60]);
        $calc = []; $form = []; $sentN = 0;
        foreach ($pr['data'] ?? [] as $r) {
            $l1 = $r['dimensions'][0]['name'] ?? ''; $l2 = $r['dimensions'][1]['name'] ?? ''; $l3 = $r['dimensions'][2]['name'] ?? ''; $v = (int)$r['metrics'][0];
            if ($l1 === 'calc') $calc[] = [$l2 . ($l3 ? ': ' . $l3 : ''), $v];
            if ($l1 === 'form' && $l2 === 'situation') $form[] = [$l3, $v];
            if ($l1 === 'form' && $l2 === 'sent') $sentN += $v;
        }
        if ($calc) { $L[] = ''; $L[] = '🧮 Калькулятор (визиты):'; foreach (array_slice($calc, 0, 6) as $x) $L[] = '• ' . $x[0] . ' — ' . $x[1]; }
        if ($form) { $L[] = ''; $L[] = '📝 Форма: начали заполнять (выбрали ситуацию), отправили — ' . $sentN . ':'; foreach (array_slice($form, 0, 7) as $x) $L[] = '• ' . $x[0] . ' — ' . $x[1]; }
    }
    if (!empty($a['pages'])) { $L[] = ''; $L[] = '📌 Популярные страницы:'; foreach ($a['pages'] as $p => $n) $L[] = '• ' . ($p === '/' ? 'главная' : urldecode($p)) . ' — ' . fmt_n($n); }
    if (!empty($a['refs'])) { $L[] = ''; $L[] = '🔗 Откуда переходили:'; foreach ($a['refs'] as $h => $n) $L[] = '• ' . $h . ' — ' . fmt_n($n); }
    $r = tg('sendMessage', ['chat_id' => $c['tg_chat_id'], 'text' => implode("\n", $L), 'disable_web_page_preview' => true]);
    if (!empty($r['ok'])) { if (!$force) file_put_contents($mark, $week); logmsg('сводка отправлена'); }
}

weekly_report(($argv[1] ?? '') === 'report');
if (($argv[1] ?? '') === 'report') exit;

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
$newFiles = [];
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
    $newFiles[] = $rel;
    $n++;
}
// Удаляем файлы, исчезнувшие из site/ в репозитории
$manifestFile = $HOME . '/.deploy_files.json';
$oldFiles = is_file($manifestFile) ? (json_decode(@file_get_contents($manifestFile), true) ?: []) : [];
$removed = 0;
if ($oldFiles) {
    $newSet = array_flip($newFiles);
    foreach ($oldFiles as $rel) {
        if (isset($newSet[$rel]) || in_array($rel, $SKIP, true) || strpos($rel, '..') !== false) continue;
        $gone = $TARGET . '/' . $rel;
        if (is_file($gone) && @unlink($gone)) {
            $removed++;
            $dir = dirname($gone);
            while ($dir !== $TARGET && is_dir($dir) && @rmdir($dir)) {
                $dir = dirname($dir);
            }
        }
    }
}
file_put_contents($manifestFile, json_encode($newFiles, JSON_UNESCAPED_UNICODE));
// deploy.php обновляет сам себя из build/deploy.php репозитория
for ($i = 0; $i < $zip->numFiles; $i++) {
    $nm = $zip->getNameIndex($i);
    if (substr($nm, -17) === '/build/deploy.php') {
        $self = $zip->getFromIndex($i);
        if ($self && strpos($self, 'drafts_answers') !== false && $self !== file_get_contents(__FILE__)) { file_put_contents(__FILE__ . '.tmp', $self); rename(__FILE__ . '.tmp', __FILE__); logmsg('deploy.php обновлён из репозитория'); }
        break;
    }
}
// служебные скрипты build/tools/*.php → ~/tools/ (вне папки сайта)
for ($i = 0; $i < $zip->numFiles; $i++) {
    $nm = $zip->getNameIndex($i);
    if (preg_match('~/build/tools/([a-z0-9_]+\.php)$~', $nm, $mm)) { @mkdir($HOME . '/tools', 0755); file_put_contents($HOME . '/tools/' . $mm[1], $zip->getFromIndex($i)); }
}
$zip->close();
@unlink($zipFile);
file_put_contents($STATE, $sha);
logmsg("обновлено до " . substr($sha, 0, 7) . ", файлов: $n" . ($removed ? ", удалено: $removed" : ""));
