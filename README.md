# Banco de questões com gerador de prova

Montar prova na mão tem três problemas que eu conheço bem: repetir questão
da prova passada, desequilibrar assunto sem perceber e, o pior, gabarito
vazando junto do arquivo do aluno.

Aqui a questão fica guardada uma vez, com componente, assunto, dificuldade e
comentário da resposta. A prova é montada com equilíbrio entre assuntos, o
arquivo do aluno sai sem resposta nenhuma e o gabarito sai separado.

## Como usar

```bash
python3 banco.py importar exemplos/questoes-exemplo.json
python3 banco.py estatisticas
python3 banco.py prova --titulo "Revisão do bimestre" \
  --componente "Desenvolvimento de Sistemas" --quantidade 5
```

Gera `prova.md` para o aluno e `prova-gabarito.md` só para o professor.
Importar o mesmo arquivo de novo não duplica questão.

## A modelagem

Quatro tabelas: `questao`, `alternativa` com marca de correta, `prova` e
`prova_questao` ligando prova com questão na ordem sorteada. Guardar quais
questões já caíram é o que permite, na próxima evolução, evitar repetir
questão da prova anterior da mesma turma.

## Cuidado que eu tomo

Questão de prova real e gabarito não vão para o GitHub. O repositório guarda
o programa e questões de estudo. Banco com prova de verdade fica no meu
computador, fora de qualquer pasta publicada.

## Testes

```bash
python3 -m unittest discover -s testes -v
```

Um dos testes garante justamente que a palavra gabarito não aparece no
arquivo do aluno.
