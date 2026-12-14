# Evolução 20 — primeira interface desktop e confirmação da integração

Execute `python ocrota_app.py` no diretório do repositório com as dependências de requirements.txt instaladas e Tk disponível. A interface local Tkinter controla o pipeline estéreo calibrado sem abrir navegador. Escolha as duas fotografias retificadas, uma nova pasta de saída, os parâmetros reais da câmera e o modo auto ou recovery. OCR espacial é opcional e requer Tesseract e os idiomas escolhidos. Não há calibração automática. A interface lê o manifesto em intervalos de 300 ms, sem bloquear a janela; em falha exibe o final do log. Não permite iniciar uma segunda execução ou fechar a janela durante o processamento. Não há cancelamento, visualizador embutido ou instalador nesta versão.

## Validação da evolução 19

GitHub Actions run 49328793858, commit d35ab82a313d1742beb35a7667c2f39982ed4cf6: concluído com sucesso. Logs do job 151791913369 confirmam 44 testes aprovados, benchmark estéreo, perfis e integração dos dois modos com OCR. Auto: 57.261 vértices e 106.037 faces; recovery: 57.388 vértices e 106.540 faces. Os números são contagens geométricas, não precisão. Artefato ocrota-regressao.zip, ID 16777635567, disponibilizado pelo GitHub (retenção 14 dias). Link: https://github.com/douglascorreacavasso/OCROTA/actions/runs/49328793858

## Validação desta evolução

3/3 testes locais do comando passaram; interface aberta em Linux/Xvfb e captura real obtida. Teste de GUI com subprocesso simulado confirmou lançamento, leitura do manifesto e atualização final. O fluxo real da GUI não foi executado nesta rodada; a integração real acima pertence ao commit anterior. Não foram homologados Windows/macOS, instaladores, visão monocular, nem novas métricas de profundidade. CI inclui instalação de Tk para os testes adicionais, mas sua nova execução ainda precisa ser confirmada. Nenhum motor anterior alterado.
