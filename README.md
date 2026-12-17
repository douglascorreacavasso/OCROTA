# OCROTA — visão 3D experimental

Autor do projeto: Douglas Corrêa Cavasso.

A versão inicial da branch main continha somente .gitignore e .gitattributes. Este módulo independente não substitui o OTA nem afirma integrar uma interface OCR inexistente no repositório.

## Executar localmente / Run locally

Python 3.10–3.12, ambiente virtual recomendado. Instale `python -m pip install -r requirements.txt`. Para o modo de fotografia única, instale também `python -m pip install -r requirements-mono.txt`.

- Uma fotografia / single photo: `python programa/motores/visao3d.py foto.jpg --out resultado-mono`. Depth Anything V2 Small, CPU ou CUDA disponível; download inicial dos pesos, sem enviar a foto para um serviço remoto. Depois, use `--offline` com o modelo em cache.
- Duas fotos estéreo retificadas / rectified stereo: `python programa/motores/visao3d.py esquerda.png --right direita.png --out resultado-stereo`. Para metros, informe `--focal-px`, `--baseline-m` e, se necessário, `--offset-px` (cx direita menos cx esquerda). `--near-m` define o corte de primeiro plano em metros. Ajuste `--num-disparities` conforme o par.
- Teste real reproduzível / real-image benchmark: `python programa/testes/test_visao3d.py --out test-results`.
- Teste monocular adicional / optional monocular validation: `python programa/testes/test_visao3d.py --mono --out test-mono`.

Use uma pasta de saída diferente para cada análise. As saídas incluem original, mapa de proximidade, máscara (0 fundo, 255 figura, 127 desconhecido), sobreposição azul/verde, figura transparente, comparativo, arrays NumPy e JSON com área e caixa aparente em pixels. A distância em metros só é emitida com estéreo calibrado. A figura é uma camada próxima, não uma segmentação semântica de pessoas/objetos. Regiões sem disparidade válida permanecem desconhecidas; o mapa monocular é relativo, normalizado por foto, e não é confiável para medir metros ou tamanho físico. O limiar automático Otsu é heurístico e pode falhar em cenas complexas.

## Homologação / Validation

Teste executado em 13/12/2026 com o par de fotos Motorcycle do Middlebury 2014, disponibilizado via scikit-image. Resultado observado: cobertura 82,86%; erro médio absoluto de disparidade 1,118 px nos pixels válidos; IoU da camada a até 3 m = 88,04%, versus baseline conceitual de toda a imagem como figura = 54,21%; correlação de ordem de profundidade (Spearman) 0,959. Não existe motor antigo OCROTA para uma comparação real de versões. O teste também verifica dados planos e inválidos e a fórmula métrica. As imagens antes/depois são geradas pelo script; não são mockups. O teste monocular foi tentado mas bloqueado pela ausência de Transformers e dos pesos e falta de acesso à rede no ambiente de execução. Não está homologado. Não há instalador nem integração OCR nesta entrega.

Referências: Depth Anything V2 (https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf); Scharstein et al., High-resolution stereo datasets with subpixel-accurate ground truth, GCPR 2014 (https://vision.middlebury.edu/stereo/data/scenes2014/); scikit-image stereo_motorcycle (https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.stereo_motorcycle). A fotografia astronaut é usada somente no teste opcional; fonte scikit-image/NASA.

Rollback: reverta o commit de introdução do módulo; os arquivos anteriores permanecem intactos.

## Evolução 2 — 13/12/2026

Controle opcional de consistência estéreo `--lr-tolerance`, inspeção de regiões `--roi` e comparação de perfis com `python programa/testes/test_quality.py`. Consulte [relatório da evolução 2](documentos/EVOLUCAO-02.md) e [métricas](documentos/metricas-evolucao-02.json).

## Evolução 3 — 13/12/2026

OCR local associado às camadas de profundidade: `python programa/motores/ocr_camadas.py resultado3d --out resultado-ocr --lang por+eng` (requer Tesseract instalado). Teste: `python -m unittest -v test_ocr_camadas`. Consulte [documentação](documentos/EVOLUCAO-03.md) e [métricas](documentos/metricas-evolucao-03.json).

## Evolução 4 — 13/12/2026

Exportação de nuvem de pontos RGB em metros (PLY) com intrínsecos explícitos e seleção de camada. Consulte [instruções e testes](documentos/EVOLUCAO-04.md).

## Evolução 5 — 13/12/2026

OCR espacial com coordenadas métricas, controle de confiança e dispersão de profundidade. Consulte [instruções, resultados e limitações](documentos/EVOLUCAO-05.md).

## Evolução 6 — 13/12/2026

Reconstrução de superfícies visíveis com triangulação que preserva camadas e rejeita saltos de profundidade. Consulte [documentação e testes](documentos/EVOLUCAO-06.md).

## Evolução 7 — 14/12/2026

[Visualizador local 3D](programa/interface/visualizador.html): abra arquivos PLY do OCROTA, gire a nuvem e isole figura ou fundo sem enviar dados. [Instruções e testes](documentos/EVOLUCAO-07.md).

## Evolução 8 — 14/12/2026

[Visualizador experimental de superfícies](programa/interface/superficies.html) com WebGL 2, validação de faces e seleção de camadas. Importação verificada; renderização aguarda homologação em dispositivo com WebGL 2. [Relatório](documentos/EVOLUCAO-08.md).

## Evolução 9 — 14/12/2026

Segmentação por continuidade de profundidade, com comparação visual, caixas e estatísticas por região: `python programa/motores/regioes3d.py resultado3d`. [Instruções e limites](documentos/EVOLUCAO-09.md).

## Evolução 10 — 14/12/2026

Medições espaciais por região: centro XYZ, distância radial e axial e extensão visível. Consulte [instruções e validação](documentos/EVOLUCAO-10.md), incluindo erros máximos encontrados.

## Evolução 11 — 14/12/2026

Triagem de confiabilidade regional com revisão de medidas discrepantes. Ainda experimental: erros graves persistem mesmo nas regiões aceitas. [Relatório e reprodução](documentos/EVOLUCAO-11.md).

## Evolução 12 — 14/12/2026

Consenso opcional SGBM + StereoBM, rejeitando correspondências divergentes. Reduz erros extremos na cena de teste ao custo de cobertura. [Resultados e limites](documentos/EVOLUCAO-12.md).

## Evolução 13 — 14/12/2026

Verificação opcional multiescala de disparidades, com recuperação seletiva e análise de pixels comuns, recuperados e descartados. [Resultados e instruções](documentos/EVOLUCAO-13.md).

## Evolução 14 — 14/12/2026

Pré-processamento opcional de exposição para estéreo, por percentis ou CLAHE, com teste de cobertura e erro em suporte comum. [Instruções e limitações](documentos/EVOLUCAO-14.md).

## Evolução 15 — 14/12/2026

Seleção automática opcional de perfil de iluminação por cobertura, com relatório de decisão. `python programa/motores/auto_fotometria.py esquerda.png direita.png`. [Validação e limites](documentos/EVOLUCAO-15.md).

## Evolução 16 — 14/12/2026

Consenso fotométrico opcional por pixel com mapa de origem e votos. Não substitui a seleção global: a cobertura cai e o erro em suporte comum pode aumentar. [Resultados e limites](documentos/EVOLUCAO-16.md).

## Evolução 17 — 14/12/2026

Recuperação conservadora opcional de lacunas, preservando disparidades válidas e exigindo concordância local. [Resultados e limites](documentos/EVOLUCAO-17.md).

## Evolução 18 — 14/12/2026

Diagnóstico e compensação experimental de diferenças de nitidez estéreo: `python programa/motores/nitidez3d.py esquerda.png direita.png`. Maior cobertura sob desfoque desigual, com compromisso de precisão. [Resultados e limites](documentos/EVOLUCAO-18.md).

## Evolução 19 — 14/12/2026

Execução unificada dos motores locais com manifesto, cópias de entrada verificadas e interrupção em falhas. [Instruções, fluxograma e limites](documentos/EVOLUCAO-19.md).

## Evolução 20 — 14/12/2026

Interface desktop local: `python programa/motores/ocrota_app.py`. Configura o par estéreo e acompanha a execução do pipeline. Regressão da evolução 19 confirmada no GitHub Actions. [Instruções e validação](documentos/EVOLUCAO-20.md).

## Evolução 21 — 14/12/2026

Visualizador desktop nativo de pontos: `python programa/motores/visualizador_local.py modelo.ply`, também acessível pela interface principal. Sem dependência de WebGL. [Validação e limites](documentos/EVOLUCAO-21.md).

## Evolução 22 — 14/12/2026

Medição interativa de vértices no visualizador local: profundidade Z, distância radial e distância A–B. [Validação e limites](documentos/EVOLUCAO-22.md).

## Evolução 23 — 14/12/2026

Histórico de medições A–B e exportação JSON/CSV com identificação SHA-256 do modelo. [Instruções e limites](documentos/EVOLUCAO-23.md).

## Evolução 24 — 14/12/2026

Superfícies triangulares em janela desktop CPU com z-buffer, filtros e rotação: `python programa/motores/superficies_local.py malha.ply`. [Validação e limites](documentos/EVOLUCAO-24.md).

## Evolução 25 — 14/12/2026

Estilos opcionais de superfície: cor média, interpolação de cores e iluminação ilustrativa de relevo. [Validação e limites](documentos/EVOLUCAO-25.md).

## Evolução 26 — 14/12/2026

Regularização experimental de picos isolados no mapa métrico, preservando camadas e lacunas. [Validação e limites](documentos/EVOLUCAO-26.md).

## Evolução 27 — 14/12/2026

Exploração e exportação interativa de regiões geométricas visíveis, com profundidade métrica ou relativa. [Validação e limites](documentos/EVOLUCAO-27.md).

## Evolução 28 — 14/12/2026

Diagnóstico preventivo de alinhamento e direção do par estéreo. `python programa/motores/diagnostico_estereo.py esquerda.png direita.png --out diagnostico` ou `--strict-stereo` no pipeline. [Validação e limites](documentos/EVOLUCAO-28.md).

## Evolução 29 — 14/12/2026

Correção opcional de translação vertical inteira com pós-verificação e recorte comum: `python programa/motores/alinhamento_estereo.py esquerda.png direita.png --out par-alinhado`. [Validação e limites](documentos/EVOLUCAO-29.md).

## Evolução 30 — 15/12/2026

Alinhamento estéreo opcional na interface e no pipeline, com atualização do centro vertical e rastreabilidade. [Instruções e limites](documentos/EVOLUCAO-30.md).

## Evolução 31 — 15/12/2026

Distribuição Windows portátil experimental via PyInstaller. O [workflow Windows](../../actions/workflows/windows.yml) disponibiliza o pacote somente após validar o executável. [Instruções e limites](documentos/EVOLUCAO-31.md).

## Evolução 32 — 15/12/2026

Correção do teste de caminhos Windows, validação da janela real e exportação de regiões no pacote congelado. [Detalhes e limitações](documentos/EVOLUCAO-32.md).

## Organização interna — PTSA

`programa/motores/` concentra os módulos Python; `programa/interface/` contém visualizadores HTML; `programa/testes/` contém regressões; `programa/ferramentas/` contém builds, benchmarks e validação. Para desenvolvimento, defina PYTHONPATH com os três diretórios Python (separador `;` no Windows e `:` no Linux) antes dos comandos de teste. A raiz mantém index, instalador oficial quando aprovado, documentação e requisitos.

## Candidato PTSA — contornos visíveis
Módulo programa/motores/contornos_visiveis.py: extrai caminhos, buracos, caixa e área exata em pixels de cada componente de figura da máscara 0/127/255; sinaliza bordas junto ao desconhecido ou ao limite da imagem. CLI: python programa/motores/contornos_visiveis.py resultado3d/mascara.png --out contornos.json. Não prova geometria física completa, não converte pixels em metros e não preenche áreas desconhecidas. Teste: PYTHONPATH=programa/motores python -m unittest discover -s programa/testes -p test_contornos_visiveis.py -v. 100 máscaras controladas com buraco e região desconhecida. Integração ao instalador ainda não recompilada.

Integração opcional: acrescente `--contours` ao CLI de `programa/motores/pipeline3d.py`; produz contornos.json e registra etapa visible_contours no manifesto, incluindo falhas explícitas. O fluxo padrão permanece inalterado. Novo teste de integração verifica exportação e falha quando a máscara não existe. O instalador 0.1.1 permanece anterior a este código.

## Candidato PTSA rodada 3 — integração desktop de contornos
A janela local agora inclui a caixa opcional "Exportar contornos", combinável com OCR e política estéreo. A opção passa --contours ao pipeline e a etapa aparece no manifesto e painel de progresso já existentes. O build PyInstaller inclui o motor de contornos. O teste de montagem de argumentos verifica opção ativada/desativada e combinação com OCR/alinhamento. A validação de interface gráfica e do novo pacote precisa ser comprovada separadamente; o instalador 0.1.1 anterior não foi substituído.

Bancada neural separada: definir PYTHONPATH=programa/motores e executar `python programa/ferramentas/neural_smoke.py`. Baixa explicitamente Depth Anything V2 público, usa fotografia pública empacotada, verifica inferência relativa, máscara, exportação e ausência de metros artificiais. Gera imagens reais de saída e JSON; não é validação de exatidão ou geometria física. Depende de rede e pesos externos.

## Rodada 5 — fusão multivista calibrada
`python programa/motores/multivista.py vistas.json --out modelo --voxel-m 0.025 --step 2`. Manifesto JSON: units="m", static_scene_declared=true, views (2–100 itens), cada item com id único, source (pasta de resultado estéreo relativa ao manifesto), intrinsics=[fx,fy,cx,cy], world_from_camera (matriz rígida 4x4). Reutiliza SceneFusion do OTA no commit a6b10695f9444786974fb4226a6f607400f9e97f, adaptado a importação OCROTA. Não aceita profundidade relativa, máscaras desconhecidas são excluídas, poses precisam ser fornecidas e verificadas externamente. PLY observado e PLY com apoio de duas ou mais vistas, JSON de cobertura; não implica registro correto nem reconstrução de superfícies ocultas. Testes sintéticos de sobreposição, máscaras, entradas inválidas e capacidade.

## Rodada 6 — validação fotográfica e profundidade neural com referência
`python programa/ferramentas/validar_multivista.py --out evidencias-multivista` usa as fotografias estéreo reais Middlebury Motorcycle, calibração conhecida e consistência bidirecional; testa fusão e reporta voxels observados, suporte de duas vistas e erro axial da profundidade esquerda contra referência. Não mede erro da nuvem fundida. A bancada neural também executa o benchmark monocular preexistente em Motorcycle (Spearman de disparidade/ordenação) e astronauta; evidência de duas fotografias, não generalização. Artefatos publicados pela CI.

## Rodada 7 — registro automático de vistas ordenadas
`python programa/motores/registrar_multivista.py vistas.json --out poses.json` aceita manifesto multivista sem matrizes, com vistas métricas ordenadas e sobrepostas, intrínsecos conhecidos e declaração de cena estática. Reutiliza ORB/PnP e validação por profundidade do VOTRA (commit 92fdb351b863de8eb3001cc6f07ce01681712633); adapta importações locais. Produz manifesto para multivista.py apenas se toda a cadeia for aceita. Não é registro global desordenado, não corrige deriva, não fecha ciclos. Teste integrado de três imagens renderizadas e rejeição sem publicar saída.

## Rodada 8 — contorno subpixel por campo contínuo
`python programa/motores/contorno_subpixel.py distancia_m.npy --level 3.0 --mask mascara.png --out iso.json` interpola isolinhas por marching squares nos valores observados; para profundidade, representa cruzamento do nível de Z, não contorno anatômico garantido. Rejeita campos binários/constantes e exclui regiões desconhecidas; marca caminhos abertos. Testa 100 círculos analíticos deslocados/fracionários e lacunas. Precisão analítica em pixels não equivale à precisão óptica ou métrica de fotografias reais.

## Rodada 9 — aprendizagem de aparência de materiais
`python programa/motores/material_learning.py train exemplos.json --validation-group sessao-teste --out materiais.json --consent` adapta o MLP supervisionado do OTA (commit 3ffa527c770cb52cf4319f588c29c915e0ad9842), acrescentando histograma de cores (537→32→4). Manifesto de recortes: image, material (paper, wood, metal, plastic), group, verified=true. Rejeita duplicatas de bytes/pixels, exige grupos independentes e todas as classes em treino e validação. `python programa/motores/material_learning.py predict recorte.png --model materiais.json` retorna candidato ou desconhecido. Não identifica composição física, propriedades mecânicas ou material fora das quatro classes; score não calibrado. Treino experimental em padrões sintéticos, sem promoção automática; acervo físico rotulado e iluminação variada pendentes.

## Rodada 10 — seis prioridades comuns
Núcleo vision_common idêntico nos três projetos: MLP de aparência de materiais, intercâmbio de atributos rotulados com consentimento (sem imagens originais), cobertura angular de poses métricas e análise por blocos 4K/8K em CPU ou CUDA explícito. Pipeline estéreo e regiões aceitam --material-model materiais.json e --material-threshold 0.8; relatório das regiões marca classificação candidata e abstém se a caixa tem menos de 60% de suporte da região. Geometria não é alterada. Com PYTHONPATH=programa/motores, `python -m vision_common.experience --help`, `python -m vision_common.coverage --help` e `python -m vision_common.hires --backend cpu --out benchmark.json`. Cobertura angular não prova superfície completa; CUDA exige hardware. Novo lançador desktop por fonte: `python vision_install.py --dest "OCROTA local" --profile full`. Consulte USO-VISION-DESKTOP.md. Não substitui o instalador EXE anterior nem é pacote assinado; pesos e Tesseract externos.

Reconstrução orbital registrada: `python -m vision_common.orbit vistas.json --out orbita --voxel-m 0.05 --step 2`. Manifesto: units=m, depth_kind=optical_z_m, static_scene_declared=true, target_xyz_m=[X,Y,Z], views com id, rgb, depth (NPY Z métrico), intrinsics, world_from_camera e mask tri-state opcional. Exporta PLY observado/multivista, NPZ e cobertura azimutal. Teste de 36 vistas analíticas de esfera; não comprova superfícies invisíveis nem pose física. O menu desktop inclui a ferramenta.

## Pacotes nativos CPU candidatos comprovados
[Windows (ZIP com instalador EXE)](https://github.com/douglascorreacavasso/OCROTA/actions/runs/49628339535/artifacts/16920249174) · [Linux (ZIP com instalador .run)](https://github.com/douglascorreacavasso/OCROTA/actions/runs/49628339535/artifacts/16921612169) · [Perfis fonte](https://github.com/douglascorreacavasso/OCROTA/actions/runs/49628339407) · [Evidências de instalação](https://github.com/douglascorreacavasso/OCROTA/actions/runs/49628339535). Aprovação de instalação, GUI, roteamento de ajuda, 4K/8K em CPU e desinstalação no executável real. Sem assinatura; macOS final em fila; perfil full e CUDA ainda não homologados. Candidato CPU separado da versão existente; modelos pesados exigem perfil full. Links temporários de artefatos do GitHub Actions.

## Mineração de vídeos e fotos — Aula ilustrada
Botão **Processar vídeos e fotos** no desktop: adicione grupos de arquivos e pastas, escolha destino, idioma, modelo e autorização de download. Salva por arquivo dados.json, transcricao.txt, aula.docx, aula.md, fotos originais, quadros, setas e recortes visuais candidatos. PTS de vídeo, transcrição local faster-whisper por palavras, OCR Tesseract por+eng, manifesto de lote e SHA-256. Setas indicam pixels alterados; não comprovam cliques. Sem limite fixo de arquivos, até 8K por quadro, sujeito a recursos. CLI com PYTHONPATH=programa/motores: `python -m vision_common.media_mining pasta video.mp4 foto.png --out mineracao --language pt --download-model --consent`. Reconhecimento de infogramas é candidato visual, não semântica universal.

### Rodada 12 — painel visual da mineração
Interface escura com acento por projeto, miniatura de foto/vídeo na seleção, contagem de itens, CPU/CUDA explícito, progresso real por quantidade de arquivos finalizados, etapa atual, última evidência e trecho de OCR/fala, botão Abrir resultados. A porcentagem não mede tempo restante. O progress.json é atualizado atomicamente; a captura estabilizada usa PTS da primeira amostra estável e registra separadamente o instante de confirmação. Indicadores ASR de probabilidade e revisão humana, não acurácia. As prévias são amostras, não reprodução em tempo real.

### Rodada 13 — identidade própria e documento A4
OTA Observation Studio (azul/ciano, navegação à esquerda); OCROTA Optical Lab (verde e âmbar, bancada horizontal); VOTRA Spatial Command (roxo e dourado, controle à direita). Símbolos geométricos próprios, cabeçalho e painel com funções existentes. Documento Word padronizado A4: título, metadados, cronologia, figuras e recortes com legenda, avisos de qualidade e paginação. Marca do projeto aplicada no desktop e DOCX. Instalador candidato Windows 0.3.0 com ícone próprio; pipelines nativos recompilam quando identidade ou relatório mudam. Não substitui o perfil full nem versões estáveis.

## Rodada 14 — análise estrutural e fotométrica
Com PYTHONPATH=programa/motores: `python -m vision_common.structure imagem.png --out estrutura` separa bordas cromáticas, intensidade ambígua, baixa luminosidade e geometria suportada por profundidade. Referência alinhada sob outra iluminação: --reference referencia.png --static-scene; --mask mascara.png; --depth-npy z.npy --intrinsics FX FY CX CY (Z métrico calibrado). Retas, curvas circulares/elípticas candidatas, contornos de máscara e microdetalhes em resolução nativa; mapas PNG, JSON e imagem de auditoria. Não converte iluminação em malha. Memória local SIFT com zoom e correspondência validada: `python -m vision_common.structure_memory remember imagem.png --out memoria.json --consent`; compare zoom.png --memory memoria.json --out comparacao.json. Pipeline estéreo aceita --structure e exporta subpasta estrutura, excluindo profundidade desconhecida. Análise opcional, não altera malha existente nem comprova geometria oculta. Desktop e empacotamento atualizados.
