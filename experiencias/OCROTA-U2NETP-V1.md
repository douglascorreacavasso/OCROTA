# Comparação U²-NetP no OCROTA

Laboratório opcional, sem substituir o contorno estável, sem downloads automáticos
e sem redistribuir pesos ou imagens. U²-NetP é uma alternativa externa da rede
[U²-Net (licença do repositório Apache-2.0)](https://github.com/xuebinqin/U-2-Net/blob/master/LICENSE);
o arquivo ONNX é distribuído separadamente pelo [rembg](https://github.com/danielgatis/rembg/blob/main/rembg/sessions/u2netp.py).
A licença do código do rembg não determina a licença dos pesos; verifique a licença
aplicável antes de redistribuir ou usar comercialmente.

Em 18 controles sintéticos com gabarito, IoU: GrabCut 100%, U²-NetP 97,85%,
U²-NetP refinado pelo contorno OCROTA 97,83%. Em uma referência sem gabarito,
concordância com o contorno estável de 76,14% (não mede acurácia); evidência
de borda 1,0523 no candidato vs 1,1513 no estável. Não há prova de melhora
em fotografias reais nem de reconstrução métrica. O ensaio usou
`assets/referencias_mascaras_gpt/ref_42.jpg` do ORIGAMI, revisão
`c6d26d7df8c22c0488c831f4afeea99caf8f5c5a`.

Para reproduzir, instale os requisitos do OCROTA e `onnxruntime==1.32.0` com
Python 3.12. Baixe localmente o
[arquivo ONNX U²-NetP publicado pelo rembg](https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx).
O adaptador exige SHA-256
`309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8`
(a soma MD5 publicada pelo rembg também foi conferida:
`8e83ca70e441ab06c318d82300c84806`).

```bash
OPENBLAS_NUM_THREADS=1 python programa/testes/bench_u2netp_contour.py u2netp.onnx
```

Passe uma imagem local após o arquivo ONNX para a comparação visual sem
gabarito. Não armazene fotos de terceiros no repositório.
