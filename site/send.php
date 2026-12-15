<?php
/**
 * Обработчик формы заявки kulevsky.ru
 * Отправляет заявку на e-mail и (если настроено) в Telegram.
 * Заявки на сервере НЕ сохраняются.
 */
header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');

$cfg = require __DIR__ . '/config.php';

function out($ok, $code = 200, $err = null) {
    http_response_code($code);
    $res = ['ok' => $ok];
    if ($err !== null) $res['err'] = $err;
    echo json_encode($res, JSON_UNESCAPED_UNICODE);
    exit;
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') out(false, 405);

// Проверка Origin (если заголовок передан)
if (!empty($_SERVER['HTTP_ORIGIN'])) {
    $host = strtolower(parse_url($_SERVER['HTTP_ORIGIN'], PHP_URL_HOST) ?? '');
    if ($host !== 'kulevsky.ru' && $host !== 'www.kulevsky.ru') out(false, 403);
}

// Защита от ботов: скрытое поле должно быть пустым
if (!empty($_POST['website'])) out(true);

// Rate limit: не более 5 заявок с одного IP за 10 минут
$ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
$rlFile = sys_get_temp_dir() . '/kulevsky_rl_' . md5($ip) . '.json';
$now = time();
$hits = is_file($rlFile) ? (json_decode(@file_get_contents($rlFile), true) ?: []) : [];
$hits = array_values(array_filter($hits, fn($t) => is_int($t) && ($now - $t) < 600));
if (count($hits) >= 5) {
    out(false, 429, 'Слишком много заявок. Пожалуйста, позвоните по телефону +7 (981) 818-01-14.');
}

$clean = function ($v, $max) {
    $v = trim((string)$v);
    $v = strip_tags($v);
    $v = preg_replace('/[\r\n]+/', "\n", $v);
    return mb_substr($v, 0, $max, 'UTF-8');
};

$name    = $clean($_POST['name'] ?? '', 80);
$phone   = $clean($_POST['phone'] ?? '', 30);
$message = $clean($_POST['message'] ?? '', 2000);
$consent = !empty($_POST['consent']);
$situation = $clean($_POST['situation'] ?? '', 80);
$detail    = $clean($_POST['detail'] ?? '', 80);
$urgent    = in_array($detail, ['Сейчас или сегодня', 'Да, прямо сейчас'], true);

$digits = preg_replace('/\D/', '', $phone);
if (strlen($digits) < 11 || !$consent) out(false, 422);

$date = date('d.m.Y H:i');
$text = ($urgent ? "🔴 СРОЧНО\n" : "") . "Новая заявка с сайта kulevsky.ru\n"
      . "Дата: $date\n"
      . "Имя: " . ($name ?: '—') . "\n"
      . "Телефон: $phone\n"
      . ($situation ? "Ситуация: $situation" . ($detail ? " — $detail" : '') . "\n" : '')
      . "Сообщение: " . ($message ?: '—') . "\n"
      . "Согласие на обработку ПДн: да";

$sent = false;

// 1. Telegram
if (!empty($cfg['tg_token']) && !empty($cfg['tg_chat_id'])) {
    $ch = curl_init('https://api.telegram.org/bot' . $cfg['tg_token'] . '/sendMessage');
    curl_setopt_array($ch, [
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => ['chat_id' => $cfg['tg_chat_id'], 'text' => $text],
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => 10,
    ]);
    $r = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    if ($r !== false && $code === 200) $sent = true;
}

// 2. E-mail
if (!empty($cfg['mail_to'])) {
    $fromAddr = trim((string)($cfg['mail_from'] ?? 'advokat@kulevsky.ru'));
    $fromName = trim((string)($cfg['mail_from_name'] ?? 'Адвокат Кулевский К.Ю.'));
    $fromHdr  = '=?UTF-8?B?' . base64_encode($fromName) . '?= <' . $fromAddr . '>';
    $subject  = '=?UTF-8?B?' . base64_encode('Заявка с сайта: ' . $phone) . '?=';
    $headers  = "MIME-Version: 1.0\r\n"
              . "Content-Type: text/plain; charset=UTF-8\r\n"
              . "From: " . $fromHdr . "\r\n";
    if (@mail($cfg['mail_to'], $subject, $text, $headers, '-f ' . $fromAddr)) $sent = true;
}

// счётчик заявок для еженедельной сводки: дата, выбранная ситуация и срочность — без данных людей
if ($sent) {
    $hits[] = $now;
    @file_put_contents($rlFile, json_encode($hits));
    @file_put_contents(dirname(__DIR__, 2) . '/.leads.log', date('c') . '|' . str_replace('|', ' ', $situation ?: '—') . '|' . ($urgent ? 'срочно' : '') . "\n", FILE_APPEND);
}

out($sent, $sent ? 200 : 500);
