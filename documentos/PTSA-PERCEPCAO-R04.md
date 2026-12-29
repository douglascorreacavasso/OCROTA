# R04 — leitura de microtexto
ocr_microtexto.run usa recortes sobrepostos, contraste e ampliação configurável, reprojeta caixas e conserva divergências e possíveis cortes. Limita resolução, quantidade de recortes e ampliação; falhas explícitas. Não recupera informação ausente na imagem. Testes injetados com 100 casos e conflitos; ganho real de CER/WER, integração híbrida e GUI pendentes. Não altera OCR anterior. Rollback: reverter R04.

CI 49922061615 bloqueada antes dos testes por HTTP 403 no repositório Microsoft do Ubuntu 26.04. Runner fixado em Ubuntu 24.04, sem desabilitar verificação de assinatura nem remover etapas de teste. Nova execução requerida.
