# OCROTA: candidato de contorno neural (experimental)

Entrypoint opcional: `observe_shape(rgb, neural_weights=arquivo_json)` retorna
`neural_candidate` separado, apenas para comparação. O campo `mask` continua
sendo o GrabCut original; modo plano e polígonos manuais não chamam a rede.
Pesos ausentes ou inválidos não removem o fallback. Não reconstrói profundidade,
escala, verso nem volume. Branch experimental; não altera a versão estável,
o instalador ou a interface.

O modelo é uma MLP com 16 neurônios ocultos e 177 parâmetros, treinada localmente,
sem modelo externo, imagens de terceiros, GPU ou download de pesos. A entrada
usa cor, diferença para borda, e posição normalizada. Ela ainda depende
de objeto aproximadamente central enquadrado sobre fundo visível.

Em 36 imagens sintéticas de sementes e família de formas diferentes do treino,
GrabCut chegou a IoU 1,000 médio; rede 0,690 e rede refinada pelo contorno real
do OCROTA 0,725. A rede não substitui o original. Em uma imagem de referência de
catálogo sem anotação, IoU de concordância com o contorno padrão foi 0,517 e a
evidência interna de borda foi menor para o candidato; isso não mede exatidão.
A foto não foi incluída no repositório. Sem evidência de generalização.

## Reproduzir no ambiente medido

Com Python 3.12, NumPy 2.3.5 e OpenCV headless 4.14.0:

```bash
python -m pip install numpy==2.3.5 opencv-python-headless==4.14.0.94
OPENBLAS_NUM_THREADS=1 python programa/testes/bench_neural_contour.py pesos-ocrota-contorno.json
```

O próprio treinamento gera os pesos JSON locais. Sob a versão e ambiente testados,
SHA-256: `3ab952e84c1d59e4ed9b0df3e91ec672187639795436c249b5cc49e4feeef4ee`.
Outros processadores e bibliotecas podem afetar arredondamentos.
Passe `--catalogue /caminho/da/imagem` para rodar também a comparação sem gabarito.
O ensaio publicado usou `assets/referencias_mascaras_gpt/ref_42.jpg` do
ORIGAMI `c6d26d7df8c22c0488c831f4afeea99caf8f5c5a`.
