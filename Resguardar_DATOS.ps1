# DATOS Intelligence v2 - Resguardo organizado y verificable
# PowerShell 5.1+; no modifica el proyecto.
[CmdletBinding()]
param(
    [string]$DestinoBase = '',
    [string]$PgDatabase = '',
    [string]$PgHost = 'localhost',
    [int]$PgPort = 5432,
    [string]$PgUser = '',
    [switch]$OmitirPostgreSQL
)
$ErrorActionPreference = 'Stop'
$proyecto = $PSScriptRoot
if (-not $proyecto) { throw 'Guarde este script en la raiz del proyecto antes de ejecutarlo.' }
if (-not (Test-Path (Join-Path $proyecto 'app')) -or -not (Test-Path (Join-Path $proyecto 'frontend'))) {
    throw 'La carpeta del script debe contener app y frontend.'
}
if (-not $DestinoBase) { $DestinoBase = Join-Path (Split-Path $proyecto -Parent) 'DATOS_RESPALDOS' }
$DestinoBase = [System.IO.Path]::GetFullPath($DestinoBase)
$proyectoNormal = [System.IO.Path]::GetFullPath($proyecto).TrimEnd('\','/')
if ($DestinoBase.StartsWith($proyectoNormal + [System.IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase) -or $DestinoBase -eq $proyectoNormal) {
    throw 'El destino debe estar fuera del proyecto.'
}
$fecha = Get-Date -Format 'yyyyMMdd_HHmmss'
$destino = Join-Path $DestinoBase "DATOS_BACKUP_$fecha"
$categorias = [ordered]@{
    '01_BACKEND'='backend'
    '02_FRONTEND'='frontend'
    '03_DOCUMENTACION'='documentacion'
    '04_EVIDENCIAS_Y_DATOS'='evidencias_datos'
    '05_AUDITORIAS'='auditorias'
    '06_CONFIGURACION'='configuracion'
}
$auxiliares = @('07_ESTRUCTURA','08_BASE_DE_DATOS','09_MANIFIESTO')
foreach ($carpeta in @($categorias.Keys) + $auxiliares) {
    New-Item -ItemType Directory -Path (Join-Path $destino $carpeta) -Force | Out-Null
}
$avisos = New-Object 'System.Collections.Generic.List[string]'
$excluidas = @('.git','node_modules','.venv','venv','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','.tox','dist','build','coverage','.next','docs/', '.\docs\tokenApiMeta.txt')
$archivos = @(Get-ChildItem -LiteralPath $proyecto -Recurse -File -Force -ErrorAction Stop | Where-Object {
    $rel = $_.FullName.Substring($proyectoNormal.Length).TrimStart('\','/')
    $partes = $rel -split '[\\/]'
    -not @($partes | Where-Object { $excluidas -contains $_ }).Count
})
if ($archivos.Count -eq 0) { throw 'No se encontraron archivos para respaldar.' }
function Get-Categoria([string]$rel) {
    $r = $rel.Replace('\','/')
    if ($r -match '^frontend/') { return '02_FRONTEND' }
    if ($r -match '^(_auditorias)/' -or $r -match '(?i)auditor') { return '05_AUDITORIAS' }
    if ($r -match '^(_migracion_docs|docs)/' -or $r -match '(?i)(master|checkpoint|invariant|satelit|satellit|readme|roadmap|arquitectura|decision|bitacora|arbol|estructura|contexto_|_frontend\.txt$|integracion)') { return '03_DOCUMENTACION' }
    if ($r -match '^(capturas|storage)/' -or $r -match '(?i)^(resultado_semantico_.*\.json|.*\.(mhtml|har|sqlite|sqlite3|db))$') { return '04_EVIDENCIAS_Y_DATOS' }
    if ($r -match '^\.vscode/' -or $r -match '^(?i)(\.env.*|\.gitignore|alembic\.ini|requirements.*\.txt|pyproject\.toml|pytest\.ini|setup\.cfg|Dockerfile.*|docker-compose.*|.*\.ps1)$') { return '06_CONFIGURACION' }
    return '01_BACKEND'
}
$inventario = @($archivos | ForEach-Object {
    $rel = $_.FullName.Substring($proyectoNormal.Length).TrimStart('\','/')
    [pscustomobject]@{ Relativa=$rel; Categoria=(Get-Categoria $rel); Bytes=$_.Length; Modificado=$_.LastWriteTime.ToString('o'); SHA256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash; Origen=$_.FullName }
})
$inventario | Select-Object Relativa,Categoria,Bytes,Modificado,SHA256 | Export-Csv (Join-Path $destino '07_ESTRUCTURA\inventario_archivos.csv') -NoTypeInformation -Encoding UTF8
$inventario.Relativa | Sort-Object | Set-Content (Join-Path $destino '07_ESTRUCTURA\tree_proyecto.txt') -Encoding UTF8
$inventario | Where-Object { $_.Categoria -eq '03_DOCUMENTACION' } | Select-Object Relativa,Bytes,Modificado,SHA256 | Export-Csv (Join-Path $destino '03_DOCUMENTACION\inventario_documentacion.csv') -NoTypeInformation -Encoding UTF8
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zipResultados = @()
foreach ($categoria in $categorias.Keys) {
    $seleccion = @($inventario | Where-Object { $_.Categoria -eq $categoria })
    if ($seleccion.Count -eq 0) { $avisos.Add("Sin archivos en $categoria"); continue }
    $zip = Join-Path (Join-Path $destino $categoria) ($categorias[$categoria] + '.zip')
    Write-Host "Comprimiendo $categoria ($($seleccion.Count) archivos)..." -ForegroundColor Cyan
    $stream = [System.IO.File]::Open($zip,[System.IO.FileMode]::CreateNew)
    try {
        $archivoZip = New-Object System.IO.Compression.ZipArchive($stream,[System.IO.Compression.ZipArchiveMode]::Create,$false)
        try {
            foreach ($f in $seleccion) {
                $entry = $archivoZip.CreateEntry($f.Relativa.Replace('\','/'),[System.IO.Compression.CompressionLevel]::Optimal)
                $origenStream = [System.IO.File]::OpenRead($f.Origen)
                try {
                    $destinoStream = $entry.Open()
                    try { $origenStream.CopyTo($destinoStream) } finally { $destinoStream.Dispose() }
                } finally { $origenStream.Dispose() }
            }
        } finally { $archivoZip.Dispose() }
    } finally { $stream.Dispose() }
    # Comprobar que cada entrada puede leerse y que su SHA256 coincide con el original.
    $lectura = [System.IO.Compression.ZipFile]::OpenRead($zip)
    try {
        if ($lectura.Entries.Count -ne $seleccion.Count) { throw "Cantidad de entradas incorrecta: $zip" }
        $esperados = @{}
        foreach ($f in $seleccion) { $esperados[$f.Relativa.Replace('\','/')] = $f.SHA256 }
        foreach ($entry in $lectura.Entries) {
            if (-not $esperados.ContainsKey($entry.FullName)) { throw "Entrada inesperada: $($entry.FullName)" }
            $sha = [System.Security.Cryptography.SHA256]::Create()
            $entradaStream = $entry.Open()
            try { $hash = [BitConverter]::ToString($sha.ComputeHash($entradaStream)).Replace('-','') } finally { $entradaStream.Dispose(); $sha.Dispose() }
            if ($hash -ne $esperados[$entry.FullName]) { throw "Hash incorrecto: $($entry.FullName)" }
        }
    } finally { $lectura.Dispose() }
    $zipResultados += [pscustomobject]@{ Categoria=$categoria; Archivo=$zip; Entradas=$seleccion.Count; Verificado=$true }
}
$estadoDB = 'OMITIDA_POR_USUARIO'
if (-not $OmitirPostgreSQL) {
    $pgdump = Get-Command pg_dump -ErrorAction SilentlyContinue
    if (-not $pgdump) {
        $estadoDB = 'PENDIENTE_PG_DUMP_NO_DISPONIBLE'
        $avisos.Add('PostgreSQL pendiente: pg_dump no esta disponible en PATH.')
    } elseif (-not $PgDatabase -or -not $PgUser) {
        $estadoDB = 'PENDIENTE_PARAMETROS'
        $avisos.Add('PostgreSQL pendiente: ejecutar con -PgDatabase y -PgUser. No se lee .env ni se guardan credenciales en el manifiesto.')
    } else {
        $dump = Join-Path $destino '08_BASE_DE_DATOS\postgresql.dump'
        Write-Host 'Exportando PostgreSQL (puede solicitar contrasena)...' -ForegroundColor Cyan
        & $pgdump.Source --format=custom --no-owner --no-acl --host=$PgHost --port=$PgPort --username=$PgUser --file=$dump $PgDatabase
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path $dump) -or (Get-Item $dump).Length -eq 0) {
            $estadoDB = 'ERROR_DUMP'
            $avisos.Add('PostgreSQL: exportacion fallida; NO considerar respaldo completo.')
        } else { $estadoDB = 'DUMP_GENERADO'; $avisos.Add('PostgreSQL: dump generado; restauracion no probada.') }
    }
}
$salidas = @(Get-ChildItem -LiteralPath $destino -Recurse -File | Where-Object { $_.Name -ne 'hashes_respaldo.csv' -and $_.Name -ne 'manifiesto.json' -and $_.Name -ne 'VERIFICACION.txt' })
$salidas | ForEach-Object { [pscustomobject]@{ Archivo=$_.FullName.Substring($destino.Length).TrimStart('\','/'); Bytes=$_.Length; SHA256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash } } | Export-Csv (Join-Path $destino '07_ESTRUCTURA\hashes_respaldo.csv') -NoTypeInformation -Encoding UTF8
$manifiesto = [ordered]@{ Fecha=(Get-Date).ToString('o'); Proyecto=$proyecto; Destino=$destino; Archivos=$inventario.Count; Zips=$zipResultados; PostgreSQL=$estadoDB; Avisos=@($avisos); RestauracionProbada=$false }
$manifiesto | ConvertTo-Json -Depth 6 | Set-Content (Join-Path $destino '09_MANIFIESTO\manifiesto.json') -Encoding UTF8
@(
    "DATOS Intelligence v2 - $fecha",
    "Proyecto: $proyecto",
    "Destino: $destino",
    "Archivos originales inventariados: $($inventario.Count)",
    "ZIP verificados (lectura y SHA256 por archivo): $($zipResultados.Count)",
    "PostgreSQL: $estadoDB",
    'Restauracion completa: NO PROBADA',
    'Los ZIP pueden contener .env, secretos y datos personales. Guardar de forma privada.',
    'Dependencias .venv y node_modules excluidas; reinstalar con requirements.txt y lockfile del frontend.',
    'No se incluyen bases externas ni datos fuera de esta carpeta.',
    'AVISOS:',
    @($avisos | ForEach-Object { "- $_" })
) | Set-Content (Join-Path $destino 'VERIFICACION.txt') -Encoding UTF8
Write-Host "Resguardo terminado: $destino" -ForegroundColor Green
Write-Host "PostgreSQL: $estadoDB" -ForegroundColor Yellow
Write-Host 'Revisar VERIFICACION.txt antes de considerar completo el resguardo.' -ForegroundColor Yellow
