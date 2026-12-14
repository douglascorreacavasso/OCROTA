# Evolução 10 — medições espaciais por região (14/12/2026)

Novo módulo medidas3d.py. Consome regiões da evolução 09 e profundidade estéreo métrica, calcula coordenadas medianas XYZ, distância radial mediana à câmera, profundidade axial Z mediana, fração de amostras válidas e extensão entre percentis 10 e 90 nos três eixos. A extensão descreve apenas pontos visíveis, não dimensões físicas completas do objeto. Imagem antes/depois com etiquetas de Z por região e JSON. Sem estimativas em metros no modo relativo. Nenhum motor anterior alterado.

Exemplo para os dados Motorcycle:
`python medidas3d.py resultado3d resultado-regioes --fx 994.978 --fy 994.978 --cx 311.193 --cy 254.877 --out resultado-medidas`
Use intrínsecos corretos da câmera retificada e regiões geradas a partir da mesma imagem; o programa valida dimensões, não a proveniência. As etiquetas podem se sobrepor.

Verificação local: python -m unittest -v test_medidas3d (2/2); teste local anterior test_regioes3d (3/3); nova CLI executada sobre os arquivos reais da evolução 09. A imagem de origem foi comparada pixel a pixel à fotografia Motorcycle de scikit-image. Comparação de medianas Z estimadas e de referência nos mesmos pixels válidos de cada região (mínimo de 30 amostras comuns): 27 regiões, mediana dos erros absolutos 0,01959 m, média 0,41331 m, máximo 2,79995 m. A média e o máximo evidenciam erros graves em algumas regiões; não afirmar precisão centimétrica geral. Não houve novo cálculo de disparidade, validação independente de tamanho físico/XYZ, inferência monocular ou regressão integral. O teste local anterior usa a cópia do módulo da evolução 09. Os arquivos originais permanecem intactos.

Rollback: reverter este commit.
