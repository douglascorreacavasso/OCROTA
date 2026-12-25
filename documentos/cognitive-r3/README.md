# OCROTA — candidato bilíngue R3 (25/12/2026)

**Integração operacional do OCR português confirmada; qualidade estrita PT parcial (3/4 holdout), sem promoção. R2 inglês permanece válido.**

A fonte candidata estende R2 `a2d3ef631ac46530b3382104355db3f2f6a1de21` sem substituir o programa instalado. No Windows, a instalação Tesseract 5.5.0.20241111 já existente foi usada diretamente, sem copiar/baixar/treinar/alterar modelos. Executável SHA-256 `ccd044d6cf16eaaad151260e1fcc5e3e1504cd1b8644e940b4f7ae3e315dd0d3`; português SHA-256 `016c6a371bb1e4c48fe521908cf3ba3d751fade0ab846ad5d4086b563f5c528c`; inglês SHA-256 `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`. O utilitário nativo de inspeção confirma rede LSTM portuguesa quantizada, camadas Lfys64/Lfx64/Lrx64/Lfx384. Como o arquivo por inclui componentes legados, o teste usa **OEM 1 explícito** (só LSTM) e diretório tessdata explicitamente indicado. Hashes dos três arquivos novamente iguais ao final.

## Alteração isolada
A função OCR nativa `recognize` e a CLI `ocr_camadas` recebem opcionais `oem` e `tessdata_dir`, sem mudança de comportamento padrão. A regressão original R2 sem opcionais foi executada em inglês e coincidiu exatamente. O adaptador R461 continua com as quatro fábricas fixadas e verificadas, preflight/final nativos, fonte/receita/contexto, memória semântica e pulse persistente. O cache de reconhecimento agora inclui o idioma pedido (ordem explícita se combinado), SHA-256 dos modelos usados, digest do executável, OEM, PSM e imagem. Cache final inclui todo o escopo de modelo/contexto. Idioma ou modelo distinto não reutiliza a inferência anterior; fonte não revista abstém. A versão R2 de Linux/eng mantém sua identidade original em branch separada. O R3 não altera o modelo nem os demais programas.

## Provas reais no Windows
90/90 verificações técnicas, mais dois testes nativos de geometria espacial. 18/18 casos com retorno igual à cadeia OCROTA nativa com mesmo OCR/máscara/metros e opções; 17 inferências candidatas vs 18 do braço nativo, uma reutilização de mesma imagem/modelo/idioma, nenhuma inferência em replays exatos.

| Grupo | Resultado independente |
|---|---|
| Português desenvolvimento | 6/6 estrito |
| Português holdout congelado, fontes distintas | 3/4 estrito |
| Inglês desenvolvimento + holdout | 4/4 estrito |
| Troca para eng na mesma imagem com acentos PT | Reprovado corretamente: ACAO CAFE CORACAO. Nova inferência, não reutilizou por. |
| por+eng na mesma imagem | Aprovado, nova inferência |
| Retorno por na mesma imagem | Aprovado; reutilizou apenas reconhecimento validado |
| Imagem em branco com verdade textual esperada | Reprovado, sem grafo positivo |

Nos dez casos portugueses: 29/30 palavras idênticas de forma literal, 30/30 quando comparadas sem diferença de caixa, 29/29 palavras acentuadas preservadas sem diferença de caixa. A única falha de holdout foi **VÔO → vôo**, retorno idêntico do motor nativo. CER daquele caso 0,1875. A prova permanece reprovada no critério literal; não foi normalizada nem retreinada para passar. Uma opção de tratamento de caixa exigiria especificação futura do uso, não ajustada depois do holdout. Nenhum dado real/privado ou captura de tela foi usado. Holdout não alimentou aprendizado; as aprovações de desenvolvimento e revisão atualizaram somente a memória semântica granular do adaptador, não o LSTM.

A CLI original foi exercitada em uma imagem portuguesa sintética e gerou comparação real de OCR, com retorno idêntico ao candidato. Benchmark mesmo trabalho (CPU local com um thread OpenMP no processo de teste): nativo p50 125,9535ms/p95 136,7646; auditoria nova p50 167,637ms/p95 210,1042 (mais lenta que a consulta nativa); repetição auditada p50 20,40435ms/p95 22,4114, **6,17×** vs repetir a mesma cadeia nativa. Não alegar aceleração de inferência fria, nem substituir o caminho original para chamadas simples.

## Uso isolado
Executar somente em cópia descartável e própria do candidato. O gerador `verify_bilingual.py` usa fontes Windows e texto sintético conhecido, congela o holdout antes da primeira inferência, usa o executável local preexistente e não cria/modifica nenhum arquivo na pasta de instalação. Para chamada nativa explicitamente portuguesa: `python programa/motores/ocr_camadas.py <fixture-sintética> --out <cópia-nova> --lang por --psm 6 --oem 1 --tesseract "C:\Program Files\Tesseract-OCR\tesseract.exe" --tessdata-dir "C:\Program Files\Tesseract-OCR\tessdata"`. O candidato possui escopo próprio, não processa documentos reais. Sem instalação, sem promoção, sem retreinar pesos de terceiros. Validação do runtime bilíngue é correta; português estrito ainda parcialmente reprovado.
