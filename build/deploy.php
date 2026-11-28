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
    if ($file) { $fh = fopen($file, 'w'); $opts[CURLOPT_FILE] = $fh; } else { $opts[CURLOPT_RETURNTRANSFER] = true; }
    curl_setopt_array($ch, $opts);
    $res = curl_exec($ch); $code = curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
    if (isset($fh)) fclose($fh);
    return [$code, $res];
}

// Не запускать из браузера
if (php_sapi_name() !== 'cli') { http_response_code(403); exit; }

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
$zip->close();
@unlink($zipFile);
file_put_contents($STATE, $sha);
logmsg("обновлено до " . substr($sha, 0, 7) . ", файлов: $n");
