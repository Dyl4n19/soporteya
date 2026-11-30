[CmdletBinding(SupportsShouldProcess)]
param([switch]$Quitar)

$ErrorActionPreference = 'Stop'
$ruleName = 'SoporteYa-Dev-Publico-TCP'
$action = if ($Quitar) { 'Quitar regla' } else { 'Bloquear conexiones entrantes TCP a 5173 y 8000 en el perfil Public' }
if (-not $PSCmdlet.ShouldProcess($ruleName, $action)) { return }

$existing = Get-NetFirewallRule -PolicyStore PersistentStore |
    Where-Object { $_.Name -eq $ruleName }
if ($existing -and $existing.Group -ne 'SoporteYa') {
    throw 'El nombre ya pertenece a otra regla del equipo.'
}
if ($Quitar) {
    if ($existing) { Remove-NetFirewallRule -PolicyStore PersistentStore -Name $ruleName }
    return
}

$rule = @{
    Name = $ruleName
    PolicyStore = 'PersistentStore'
    Direction = 'Inbound'
    Action = 'Block'
    Profile = 'Public'
    Enabled = 'True'
    Protocol = 'TCP'
    LocalPort = @('5173', '8000')
}
if ($existing) {
    Set-NetFirewallRule @rule
} else {
    New-NetFirewallRule @rule -Group 'SoporteYa' -DisplayName 'SoporteYa - puertos de desarrollo' | Out-Null
}
