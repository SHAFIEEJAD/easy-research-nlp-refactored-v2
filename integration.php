<?php
require getenv('BACKEND_DIR').'/vendor/autoload.php';
$app = require getenv('BACKEND_DIR').'/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
config(['services.translation.url' => 'https://backend:'.getenv('NLP_SERVICE_SECRET').'@localhost:9443/translate']);
$text = "Éthique & énergie.";
$result = (new App\Services\ResearchClient())->translate($text);
if ($result['article'] !== $text || count($result['terms']) !== 2 || $result['target_language'] !== 'ar') {
    throw new RuntimeException('Unexpected glossary response');
}
echo "Laravel HTTPS translation contract passed\n";
