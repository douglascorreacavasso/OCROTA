# Evolução 21 — visualizador nativo de nuvens de pontos

Nova janela Tkinter com renderização CPU via Pillow, sem navegador ou WebGL. Abre os PLY binários OCROTA (nuvens ou malhas), mostra a amostra de vértices em projeção ortográfica, permite rotação, zoom, filtro figura/fundo e cores originais ou por camada. O arquivo original não é alterado. Limites: 90 MiB, 2 milhões de vértices e 4 milhões de faces declaradas; amostra determinística de até 30 mil pontos por camada. Valida esquema, comprimento do arquivo, coordenadas e camadas; não lê índices de faces, não renderiza triângulos nem reconstrói superfícies. As contagens de faces são declaradas pelo cabeçalho. Não é substituto do visualizador WebGL de superfícies.

Uso: python visualizador_local.py [modelo.ply]. A interface principal ganhou botão para abrir a janela e, se disponível, carregar a malha do último resultado. Também funciona de forma independente.

Teste local efetivamente realizado: 3/3 testes unitários passaram (filtros, rotação e zoom no renderizador, arquivo inválido e truncado). Janela real aberta em Linux com Xvfb, usando malha Motorcycle existente da evolução 6: 76.448 vértices, 145.414 faces declaradas, 60.000 pontos amostrados e 30.000 na camada figura. Capturas reais de ambas as vistas. As ações de filtro, cor e rotação foram acionadas programaticamente; o botão novo na interface principal não foi testado de ponta a ponta nesta rodada. Sem homologação Windows/macOS, medição de FPS, nova métrica de profundidade ou validação monocular. Não altera os motores anteriores.

A regressão da evolução 20 (run 49330085262) foi confirmada como concluída com sucesso antes desta publicação. A regressão da evolução 21 ainda precisa ser confirmada.
