<?php
// Выгрузка статистики за период для анализа: Метрика + журнал сервера. Ключи не выводит.
// Вызывается из deploy.php (разовая выгрузка) или из консоли: php ym_month.php [дней]
function ymq($c, $p) {
  if (empty($c['ym_token'])) return ['error' => 'no token'];
  $url = 'https://api-metrika.yandex.net/stat/v1/data?' . http_build_query($p + ['ids' => 96344937, 'accuracy' => 'full', 'lang' => 'ru']);
  $ch = curl_init($url); curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 40, CURLOPT_HTTPHEADER => ['Authorization: OAuth ' . $c['ym_token']]]);
  $r = json_decode(curl_exec($ch), true); $code = curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
  if ($code !== 200) return ['error' => $code, 'msg' => $r['message'] ?? ''];
  $rows = []; foreach ($r['data'] ?? [] as $d) $rows[] = ['d' => array_map(fn($x) => $x['name'] ?? $x['id'] ?? '', $d['dimensions']), 'm' => $d['metrics']];
  return ['totals' => $r['totals'] ?? null, 'rows' => $rows];
}

function stats_main($days = 31) {
    $HOME = getenv('HOME') ?: dirname(__DIR__);
    if (!is_dir($HOME . '/www')) $HOME = dirname(__DIR__);
    $TARGET = $HOME . '/www/kulevsky.ru';
    $c = function_exists('cfg') ? cfg() : (@include $TARGET . '/config.php');
    if (!is_array($c)) $c = [];
    $tz = new DateTimeZone('Europe/Moscow');
    $end = new DateTime('yesterday', $tz); $start = (clone $end)->modify('-' . ($days - 1) . ' days');
    $pend = (clone $start)->modify('-1 day'); $pstart = (clone $pend)->modify('-' . ($days - 1) . ' days');
    $M = 'ym:s:visits,ym:s:users,ym:s:pageviews,ym:s:bounceRate,ym:s:avgVisitDurationSeconds,ym:s:pageDepth';
    $d1 = $start->format('Y-m-d'); $d2 = $end->format('Y-m-d');
    $base = ['date1' => $d1, 'date2' => $d2];
    $out = ['period' => [$d1, $d2], 'prev' => [$pstart->format('Y-m-d'), $pend->format('Y-m-d')]];
    $out['ym_daily'] = ymq($c, $base + ['metrics' => $M, 'dimensions' => 'ym:s:date', 'sort' => 'ym:s:date', 'limit' => 100]);
    $out['ym_prev_totals'] = ymq($c, ['date1' => $out['prev'][0], 'date2' => $out['prev'][1], 'metrics' => $M]);
    $out['ym_sources'] = ymq($c, $base + ['metrics' => 'ym:s:visits,ym:s:users,ym:s:bounceRate', 'dimensions' => 'ym:s:lastTrafficSource', 'sort' => '-ym:s:visits']);
    $out['ym_engines'] = ymq($c, $base + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:lastSearchEngineRoot', 'sort' => '-ym:s:visits']);
    $out['ym_phrases'] = ymq($c, $base + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:lastSearchPhrase', 'sort' => '-ym:s:visits', 'limit' => 40]);
    $out['ym_referrers'] = ymq($c, $base + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:lastReferalSource', 'sort' => '-ym:s:visits', 'limit' => 20]);
    $out['ym_social'] = ymq($c, $base + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:lastSocialNetwork', 'sort' => '-ym:s:visits', 'limit' => 20]);
    $out['ym_landing'] = ymq($c, $base + ['metrics' => 'ym:s:visits,ym:s:bounceRate,ym:s:avgVisitDurationSeconds', 'dimensions' => 'ym:s:startURLPath', 'sort' => '-ym:s:visits', 'limit' => 30]);
    $out['ym_pages'] = ymq($c, $base + ['metrics' => 'ym:pv:pageviews', 'dimensions' => 'ym:pv:URLPath', 'sort' => '-ym:pv:pageviews', 'limit' => 40]);
    $out['ym_devices'] = ymq($c, $base + ['metrics' => 'ym:s:visits,ym:s:bounceRate', 'dimensions' => 'ym:s:deviceCategory', 'sort' => '-ym:s:visits']);
    $out['ym_cities'] = ymq($c, $base + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:regionCity', 'sort' => '-ym:s:visits', 'limit' => 12]);
    $out['ym_new'] = ymq($c, $base + ['metrics' => 'ym:s:visits,ym:s:users', 'dimensions' => 'ym:s:isNewUser']);
    $out['ym_hours'] = ymq($c, $base + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:hour', 'sort' => 'ym:s:hour', 'limit' => 24]);
    $out['ym_dow'] = ymq($c, $base + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:dayOfWeek', 'sort' => 'ym:s:dayOfWeek']);
    $out['ym_params'] = ymq($c, $base + ['metrics' => 'ym:s:visits', 'dimensions' => 'ym:s:paramsLevel1,ym:s:paramsLevel2,ym:s:paramsLevel3', 'sort' => '-ym:s:visits', 'limit' => 60]);
    $out['ym_goals'] = ymq($c, $base + ['metrics' => 'ym:s:sumGoalReachesAny', 'dimensions' => 'ym:s:date', 'sort' => 'ym:s:date', 'limit' => 100]);
    // журнал сервера по дням
    $bot = '~bot|spider|crawl|slurp|curl|wget|python|go-http|java/|php/|monitor|preview|headless|lighthouse|scan|http-client|okhttp|axios|facebookexternalhit|telegram~i';
    $files = array_merge(glob($HOME . '/logs/*kulevsky*access*') ?: [], glob($HOME . '/logs/*/*kulevsky*access*') ?: []);
    $from = (clone $start)->setTime(0,0)->getTimestamp(); $to = (clone $end)->modify('+1 day')->setTime(0,0)->getTimestamp();
    $daily = []; $pages = []; $refs = []; $first = null; $last = null; $botpv = 0;
    foreach ($files as $f) {
      $gz = substr($f, -3) === '.gz'; $h = $gz ? @gzopen($f, 'r') : @fopen($f, 'r'); if (!$h) continue;
      while (($line = $gz ? gzgets($h) : fgets($h)) !== false) {
        if (!preg_match('~^(\S+) \S+ \S+ \[([^\]]+)\] "GET (\S+) [^"]*" (\d{3}) \S+ "([^"]*)" "([^"]*)"~', $line, $m)) continue;
        [, $ip, $dt, $path, $st, $ref, $ua] = $m;
        $p = strtok($path, '?'); if ($st !== '200' || !preg_match('~(/|\.html)$~', $p)) continue;
        $t = strtotime(str_replace('/', ' ', preg_replace('~:~', ' ', $dt, 1))); if ($t === false) continue;
        $first = $first === null ? $t : min($first, $t); $last = $last === null ? $t : max($last, $t);
        if ($t < $from || $t >= $to) continue;
        if (preg_match($bot, $ua)) { $botpv++; continue; }
        $day = (new DateTime('@' . $t))->setTimezone($tz)->format('Y-m-d');
        $daily[$day]['pv'] = ($daily[$day]['pv'] ?? 0) + 1; $daily[$day]['v'][$ip . '|' . $ua] = 1;
        $pages[$p] = ($pages[$p] ?? 0) + 1;
        $host = parse_url($ref, PHP_URL_HOST); if ($host && stripos($host, 'kulevsky.ru') === false) { $host = preg_replace('~^www\.~', '', $host); $refs[$host] = ($refs[$host] ?? 0) + 1; }
      }
      $gz ? gzclose($h) : fclose($h);
    }
    ksort($daily); foreach ($daily as $k => $v) $daily[$k] = ['pv' => $v['pv'], 'visitors' => count($v['v'])];
    arsort($pages); arsort($refs);
    $out['log'] = ['files' => array_map('basename', $files), 'covered' => [$first ? date('c', $first) : null, $last ? date('c', $last) : null], 'daily' => $daily, 'pages' => array_slice($pages, 0, 30, true), 'refs' => array_slice($refs, 0, 20, true), 'bot_pageviews' => $botpv];
    // заявки
    $lead = []; foreach (@file($HOME . '/.leads.log', FILE_IGNORE_NEW_LINES) ?: [] as $l) { $p = explode('|', trim($l)); $t = strtotime($p[0]); if ($t >= $from && $t < $to) $lead[] = [date('Y-m-d', $t), $p[1] ?? '', $p[2] ?? '']; }
    $out['leads'] = $lead;
    return $out;
}
if (PHP_SAPI === 'cli' && isset($argv[0]) && realpath($argv[0]) === __FILE__) echo json_encode(stats_main((int)($argv[1] ?? 31)), JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
// v2
