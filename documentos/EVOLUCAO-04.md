# Evolução 04 — reconstrução 3D por nuvem de pontos

Módulo aditivo, sem alterar motores anteriores. Projeta pixels com profundidade métrica Z para coordenadas X,Y,Z no sistema da câmera retificada (X direita, Y baixo, Z para frente). Preserva RGB e camada, descarta pixels desconhecidos e inválidos, permite exportação de figura ou fundo separadamente. Arquivo PLY binário e relatório JSON. Não cria superfícies ocultas nem malha fechada. A precisão depende da calibração e da disparidade de entrada. Não confundir profundidade axial Z com distância radial.

Após gerar relatório estéreo calibrado com visao3d.py, execute:

`python nuvem3d.py resultado3d --fx 994.978 --fy 994.978 --cx 311.193 --cy 254.877 --step 2 --layer all --out resultado-nuvem`

Os parâmetros são do exemplo Motorcycle em resolução reduzida, não valores universais. Use os intrínsecos da câmera esquerda retificada na resolução efetivamente processada. O programa não verifica a origem da calibração fornecida. Use pastas diferentes para cada análise. O modo relativo monocular é explicitamente recusado.

Teste: `python -m unittest -v test_nuvem3d`. Executado localmente com cópia das rotinas estéreo, métrica e relatório anteriores: 3/3 aprovados. Cena Motorcycle real, 76.448 pontos com amostragem de dois pixels em cada eixo: 46.011 de primeiro plano, 30.437 de fundo. MAE de Z nos pontos exportados com referência válida: 0,0544773899 m; não é erro XYZ independente nem melhora da disparidade. Testados reprojeção, contagem e tamanho do PLY, validação de parâmetros, exclusão de incógnitas e bloqueio de relatório relativo. Não foi executada a suíte completa do repositório nesta rodada. Sem homologação monocular, GUI ou instalador.

Calibração e dados: https://scikit-image.org/docs/0.26.x/api/skimage.data.html#skimage.data.stereo_motorcycle

Rollback: reverter apenas este commit.
