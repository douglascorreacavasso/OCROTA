# Evolução 19 — execução unificada e rastreabilidade

`pipeline3d.py` orquestra os motores existentes de profundidade estéreo calibrada, regiões, medidas, nuvem, malha e OCR espacial opcional. Modos: auto (evolução 15) e recovery (evolução 17). O modo auto permanece padrão. O diretório de saída deve ser novo. O manifesto registra calibração declarada, SHA-256 das entradas, cópias de trabalho e etapas completadas ou falhas. Nenhuma etapa posterior é iniciada após uma falha. Não há envio de imagens pela rotina; as cópias ficam no diretório de saída. A verificação de dimensões não comprova retificação nem calibração correta. O manifesto contém caminhos locais; revise antes de compartilhar.

Exemplo exclusivo para Motorcycle:
```
python pipeline3d.py esquerda.png direita.png --out resultado-completo --fx 994.978 --fy 994.978 --cx 311.193 --cy 254.877 --baseline-m 0.193001 --offset-px 31.086 --ocr --lang eng
```
Use os parâmetros da própria câmera. Para OCR instale Tesseract e os idiomas solicitados. Acrescente `--mode recovery` para recuperação conservadora. Não reutilize o mesmo diretório de saída.

Validação local efetivamente executada: 3/3 testes de orquestração com módulos simulados (sequência, manifesto, bloqueio de sobrescrita, entradas duplicadas, modo recovery e interrupção por falha); ajuda CLI executada. O DNS local continua impedindo checkout do GitHub, portanto não se afirma que a cadeia real passou. Foi acrescentado `validar_integracao.py --out evidencias-integracao`, que usa a fotografia real Motorcycle e verifica ambos os modos, coerência de máscaras e regiões, medidas, conteúdo binário PLY e OCR. Executar também `python -m unittest discover -v`, `python test_visao3d.py --out evidencias-base` e `python test_quality.py` em checkout com dependências e Tesseract. Esses testes integrais ainda não foram executados nesta rodada. Não houve nova métrica de precisão nem homologação monocular. Nenhum motor anterior foi alterado.

Fluxo: par retificado + calibração -> cópias verificadas -> profundidade auto/recovery -> regiões -> medidas -> nuvem -> malha -> OCR opcional -> manifesto. Em erro: manifesto de falha, preservação dos resultados parciais, interrupção do fluxo.
