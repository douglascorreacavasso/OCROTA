# Evolução 03 — OCR associado à profundidade (13/12/2026)

Novo módulo opcional, sem alterar o motor de profundidade existente. OCR local via Tesseract instalado no sistema e disponível no PATH (idiomas por e eng para o padrão; teste em inglês). O caminho pode ser configurado por --tesseract. Nenhuma imagem é enviada a serviço remoto.

1. Execute visao3d.py e obtenha a pasta do relatório.
2. Execute `python ocr_camadas.py resultado3d --out resultado-ocr --lang por+eng`.
3. Consulte ocr.json e ocr_comparativo.png. Antes: caixas OCR brancas. Depois: verde = primeiro plano; azul = fundo; amarelo = desconhecido. A cor representa a camada, não a correção do reconhecimento textual.

Cada detecção conserva texto, confiança OCR, caixa, frações por camada e mediana métrica opcional. O limiar padrão de 70% é configurável (--min-fraction), não é probabilidade calibrada. Caixas mistas permanecem desconhecidas. Distância só é extraída de pixels válidos da camada dominante e de relatório estéreo calibrado. Arquivos métricos residuais de relatório relativo são ignorados. Sem filtragem de confiança OCR nesta versão: falsos positivos ainda aparecem.

Validação executada localmente: python -m unittest -v test_ocr_camadas (3 testes aprovados), python test_quality.py e python test_visao3d.py --out regression-v3 (ambos aprovados, métricas de profundidade preservadas). OCR de página real skimage.data.page: 37 detecções com máscara artificial de primeiro plano, nenhuma distância. Cena estéreo real Motorcycle: 20 detecções brutas, 5 primeiro plano, 8 fundo, 7 desconhecidas; inclui falsos positivos e não mede acurácia OCR ou classificação semântica. Não houve validação monocular. O OCR original continua ausente; esta é uma integração nova e independente via arquivos. Não há instalador ou GUI.

Rollback: reverter este commit. Testes antigos e motor permanecem intactos.
