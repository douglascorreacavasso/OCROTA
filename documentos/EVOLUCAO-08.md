# Evolução 08 — superfícies 3D em WebGL 2 (14/12/2026)

Nova página superficies.html, independente do visualizador leve anterior. Renderização de triângulos indexados com teste de profundidade, modo de pontos, seleção de camada, cor RGB ou por camada, rotação e zoom. Importador PLY valida também índices, triângulos e consistência das camadas. Não cria geometria nova, nem suaviza ou preenche superfícies ocultas. Requer WebGL 2; se indisponível, indica o visualizador anterior. Limites de importação: 90 MiB, 2 milhões de vértices e 4 milhões de faces.

Validação local em Node.js do parser com os dois PLY reais já gerados da fotografia Motorcycle (Middlebury): malha com 76.448 vértices, 145.414 faces válidas (88.706 figura; 56.708 fundo); nuvem com 76.448 vértices e zero faces (46.011 figura; 30.437 fundo). O teste de Chromium headless foi bloqueado por indisponibilidade de WebGL 2 e confirmou a mensagem de fallback. Portanto, renderização, rotação e demais controles da nova página NÃO foram homologados visualmente. Não houve nova execução dos motores Python nem regressão integral. Os valores são contagens de geometria existente, não ganho de precisão. Nenhum motor anterior foi modificado.

Rollback: reverta este commit.
