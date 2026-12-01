# Despliega la app final, comprueba y deja la fila en docs/REGISTRO_DESPLIEGUES.md (sincronía git <-> AWS).
# Uso:  .\scripts\desplegar_y_registrar.ps1      (requiere sesión: aws login --profile rfha --region us-east-2)
$ErrorActionPreference = "Continue"
$py = ".\.venv\Scripts\python.exe"
$url = "https://ypybm0azfg.execute-api.us-east-2.amazonaws.com"
$log = "$env:TEMP\rfha_desplegar.txt"

git add -A *> $log
git commit -m "docs(distribuido): auditoria, defensa y demo distribuida; prueba de humo de syllabus" *>> $log
git push origin mejora/syllabus *>> $log
$commit = (git rev-parse --short HEAD)

& $py -m pytest -q -p no:cacheprovider *>> $log
& $py scripts\deploy_aws.py app --profile rfha --region us-east-2 *>> $log
"--- health" >> $log
(Invoke-RestMethod "$url/health" | ConvertTo-Json -Compress) *>> $log
"--- smoke app" >> $log
& $py scripts\smoke_aws.py app $url *>> $log
"--- smoke syllabus" >> $log
& $py scripts\smoke_syllabus.py $url *>> $log
"--- demo distribuido" >> $log
& $py scripts\demo_distribuido.py $url *>> $log

$health = Invoke-RestMethod "$url/health"
$fecha = Get-Date -Format "yyyy-MM-dd"
$estado = if ($health.commit -eq $commit) { "coincide" } else { "NO coincide (AWS: $($health.commit))" }
Add-Content docs\REGISTRO_DESPLIEGUES.md "| $fecha | ``mejora/syllabus`` | ``$commit`` | ``rfha-app`` | ``GET /health`` $estado; ``smoke_aws.py``, ``smoke_syllabus.py`` y ``demo_distribuido.py`` en ``$log`` | $url |"
git add docs\REGISTRO_DESPLIEGUES.md *>> $log
git commit -m "docs(despliegues): registrar despliegue de $commit" *>> $log
git push origin mejora/syllabus *>> $log
"FIN" >> $log
