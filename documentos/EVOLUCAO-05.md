# Evolução 05 — OCR espacial com controle de confiança

Novo módulo independente: associa caixas de OCR a coordenadas métricas X, Y, Z (eixos da câmera retificada). Usa apenas pixels válidos da camada dominante; registra mediana das coordenadas e percentis 10/90 de Z, que expressam dispersão espacial, não intervalo estatístico de confiança. Detecções com confiança OCR abaixo de 50 ou menos de 10 amostras não recebem posição. Limiares configuráveis, não calibrados. A posição é da região da caixa, não necessariamente da superfície exata dos caracteres. O modo relativo é recusado.

Após gerar relatório estéreo calibrado:

`python ocr_espacial.py resultado3d --fx 994.978 --fy 994.978 --cx 311.193 --cy 254.877 --out resultado-espacial --lang eng`

Os intrínsecos são os usados no exemplo Motorcycle anterior; não são universais e devem corresponder à imagem retificada. A saída inclui OCR convencional, associação por camada, imagem ocr_espacial.png (verde: posição estimada; amarelo: sem posição) e ocr_espacial.json. Requer Tesseract.

## Verificação realizada

Dois testes unitários executados localmente com sucesso (python -m unittest -v test_ocr_espacial). Teste adicional da função locate com as 20 detecções OCR anteriormente obtidas na fotografia Motorcycle e disparidade SGBM recalculada: 3 regiões receberam coordenadas, 16 foram bloqueadas por confiança baixa e 1 por camada desconhecida. As três regiões aceitas incluem símbolos isolados (|, i, —_), portanto não provam reconhecimento textual correto. A classificação por confiança não elimina falsos positivos. Não houve referência independente de posição XYZ, nem teste ponta a ponta da nova CLI ou nova execução de toda a suíte de regressão. Sem validação monocular nesta rodada.

Os arquivos dos motores anteriores não foram alterados. Rollback: reverter este commit.
