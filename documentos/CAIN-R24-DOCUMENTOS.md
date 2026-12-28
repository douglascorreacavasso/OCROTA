# OCROTA 0.1.2-cain-r24 — candidato documentário (28/12/2026)

Nova função "OCR de documento (CAIN se necessário)" no desktop OCROTA. Usa o
reconhecedor local Tesseract já utilizado no motor OCR existente, sem cálculos
de distância, reconhecimento de pessoas, câmera, robótica ou vigilância.

A seleção explícita exige documento local autorizado e nova pasta. Quando OCR normal PSM11 atinge o objetivo, encerra sem CAIN ou banco. Caso contrário, o CAIN R24
autêntico (manifesto SHA-256 preservado) monta planos fechados de contraste,
nitidez, filtro mediano e modos OCR. Caso os perfis simples não atinjam o objetivo, combina dois filtros distintos antes de avaliar OCR. O receptor valida os passos, executa até oito variantes por fase
com geometria preservada e apresenta o OCR original (PSM11) sem trocar seu
resultado automaticamente. Confiança média Tesseract é diagnóstico, não exatidão calibrada. A opção --expected compara a transcrição de referência autorizada normalizada (ignora caixa/espaços, preserva pontuação) e só registra estratégia verificada se baseline falha e alternativa acerta exatamente. --explore solicita alternativas mesmo quando baseline passa. Nenhum dado de imagem/texto vai ao processo Node.

Uso por CLI (Python e Node 22+ e Tesseract locais):
    python programa/motores/iniciar_ocrota.py --tool ocr_cain documento.png --out nova-pasta --authorized-document --lang por+eng

Relatório ocr-cain.json mantém baseline e alternativas. Revisão humana, por
recibo emitido localmente:
    python programa/motores/iniciar_ocrota.py --tool ocr_cain --feedback RECIBO --verdict accept
    python programa/motores/iniciar_ocrota.py --tool ocr_cain --feedback RECIBO --verdict reject

SQLite separado em LOCALAPPDATA/OCROTA/cain24-documents.sqlite guarda somente
hashes e planos com veredito, não palavras ou imagem. Um recibo só admite uma
revisão. Feedback reconstruído no grafo real CAIN R17 (núcleo de aprendizado
incluído na base R24), pesos de acertos/erros persistidos e empregados na
ordenação de ações da próxima consulta. Não há fusão dos bancos, pesos de
rede neural treinados, nem ativação de macros R24 sem evidência. A falta de
Node ou falha de CAIN mantém baseline e registra fallback.

Validação local: janela real pelo launcher, 10 testes desktop existentes,
teste integrado de documento sintético (OCR real Tesseract + processo Node,
original SHA inalterado, alternativas, aceite/rejeição, deduplicação,
reabertura, isolamento de dois perfis, abstenção/fallback, autorização
obrigatória e recusa sobrescrever pasta). Mini-holdout sintético Windows (3 textos novos, sementes 918,193,623, ruído gaussiano 25 e blur 1): baseline 0/3, candidato 2/3; dois perfis median+PSM em cada sucesso, quatro recibos verificados; um caso sem recuperação mesmo após combinações, sem falsos positivos. Não prova melhoria em documentos reais nem instalação completa. Não foi localizada instalação
registrada de OCROTA no PC; artefato antigo release.json permanece histórico.

Para rollback, não usar nova opção e retornar ao commit anterior da branch.
Dados de experiência segregados podem ser preservados mesmo após rollback.

O CLI OCR existente ocr_camadas.py também aceita --authorized-document para encaminhar arquivo documental ao mesmo fluxo; modo espacial anterior não se altera.
