#!/bin/bash
# CP-25 sobre CodigoFuenteETB: aplica los límites del informe, corre las partes y deja el ambiente como estaba.
cd "$(dirname "$0")"
PY=python
PWPY="$HOME/qa-browsers/pw1641/Scripts/python.exe"
T0=$(date +%s)
echo "inicio $(date '+%F %T')"
docker update --cpus 1 --memory 512m --memory-swap 512m cuidarteplus-backend-et
docker update --cpus 1 --memory 1g --memory-swap 1g cuidarteplus-postgres-et
docker update --cpus 0.5 --memory 256m --memory-swap 256m cuidarteplus-frontend-et
for p in "base" "A 1" "A 2" "A 3" "B 1" "B 2" "B 3" "C" "E" "F" "G"; do
  s=$(date +%s); echo "== parte $p $(date '+%T')"; $PY run.py $p; echo "   duración $(( $(date +%s)-s )) s"
done
s=$(date +%s); echo "== parte D $(date '+%T')"; "$PWPY" parte_d.py; echo "   duración $(( $(date +%s)-s )) s"
echo "total $(( $(date +%s)-T0 )) s"
cd ../../../CodigoFuenteETB && docker-compose up -d --force-recreate
sleep 20
cd ../resultados/examen && $PY -c "from qa import restore; print('restore base', restore())"
echo SECUENCIA_COMPLETA $(date '+%F %T')
