# Evolução 06 — reconstrução de superfícies visíveis

Módulo aditivo de triangulação de profundidade estéreo calibrada. Conecta apenas amostras válidas da mesma camada, rejeitando faces com variação de Z acima de jump_m + jump_rel * min(Z). Padrão: 0,03 m + 3%, configurável; step=2. Exporta PLY binário com vértices RGB, camadas e faces. Não fecha buracos, não reconstrói superfícies ocultas e não certifica ausência de todas as interseções. Os vértices sem faces são preservados. Com amostragem maior que um pixel, detalhes intermediários podem ser perdidos. A calibração é fornecida pelo operador.

Após gerar relatório estéreo calibrado, execute:

`python malha3d.py resultado3d --fx 994.978 --fy 994.978 --cx 311.193 --cy 254.877 --out resultado-malha`

Intrínsecos específicos do exemplo Motorcycle, não valores universais. Teste: `python -m unittest -v test_malha3d` (4/4 aprovados localmente). Teste adicional com fotografia real skimage.data.stereo_motorcycle, disparidade recalculada com os parâmetros SGBM padrão da evolução 01, máscara métrica a 3 m: 76.448 vértices, 148.673 faces candidatas válidas, 145.414 aceitas (88.706 no primeiro plano), 979 rejeitadas por mistura de camadas e 2.280 por salto de profundidade dentro da mesma camada. Verificado que todas as faces aceitas respeitam os dois critérios e que as contagens fecham. Trata-se de uma comparação de triangulação sem/com filtro, não de uma medida de acurácia geométrica contra malha de referência. Não houve execução da suíte de regressão integral nem validação monocular. Os motores anteriores não foram alterados. Rollback: reverter este commit.
