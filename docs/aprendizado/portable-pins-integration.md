# Aprendizado de integração: dependências portáteis com identidade verificável

Em um consumidor local de observação de interfaces, a dependência de clones de desenvolvimento causa falha quando seus diretórios são removidos ou movidos. Evitar descoberta implícita de módulos e não recuperar dependências procurando todos os discos. Um pacote mínimo, com fontes próprias verificadas pelo Git e pelos hashes históricos, pode usar identidades relativas estáveis. Alias histórico somente de uma identidade previamente registrada; não aceite nomes de arquivos soltos, caminhos arbitrários, reparse points ou hash divergente. Verifique o conjunto completo antes da importação e antes de cada trabalho. Módulo Python carregado com nome privado e bytes verificados; não deixar shadowing global no import.

Recibos anteriores são imutáveis. A validação traduz apenas a identidade conhecida à fonte exata; jamais atualiza o hash antigo para fazer passar. Verifique SHA do material e da política, preserve estado de quarentena e hipóteses; sem promoção automática. Mantém-se distinção entre evidência de aparência/contorno e geometria física. A representação ampliada para OCR, se usada, é interpolação explícita e não evidência nova.

Prova agregada: nove fontes com identidade histórica/Git exata; 10 testes de dependências, 17 testes de resolução, 1 teste de serviço nativo em fixture sintética (cinco fases, OCR local, quatro fábricas, sem execução física); uma verificação de symlink real não pôde ser realizada por restrição do Windows, e o escape simulado foi recusado. Não é demonstração de capacidade de produção ou qualidade visual generalizada. Nenhuma fonte privada, imagem, código de terceiros, manifesto real ou banco acompanha esta nota.

## Particularidade do motor
Contrato: OCR local e contorno RGB, sem imagem externa enviada. OCR pode se abster; a identidade do recorte nativo e da representação interpolada deve permanecer distinta.

## Fontes públicas verificadas
- `programa/motores/ocr_camadas.py` — blob Git `6dddd281bf35326f5acbc843ad920f5780df68fe`, SHA-256 `9a7bab5e8d9cb8fa8261a2dd3325d39182d6c9860b47e9997db3c075be669b97`.
- `programa/motores/contour_observation.py` — blob Git `d542df56d81f4b4c1631435e97e559b55e349e43`, SHA-256 `6143a9d2cf121a5a473e44ffb5286fba7b8936bd91c86f43ecf50a101acdc75b`.
