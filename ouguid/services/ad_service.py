"""Active Directory queries. Every method is blocking and returns (ok, data_or_error).

Call them from a worker thread (see ui.task_runner.TaskRunner).
"""
from .powershell import execute, ps_str

_DOMAIN = r"""
    $d = Get-ADDomain @sp
    'OK:' + (ConvertTo-Json -InputObject @{ Root = [string]$d.DistinguishedName; DNS = [string]$d.DNSRoot } -Compress)
"""

_OUS = r"""
    $base = __BASE__
    $ous = Get-ADOrganizationalUnit @sp -Filter * -SearchBase $base -SearchScope Subtree `
        -Properties objectGUID, Description, whenCreated, whenChanged, ProtectedFromAccidentalDeletion
    $r = @(foreach ($o in $ous) {
        $c = ''; if ($o.whenCreated) { $c = $o.whenCreated.ToString('yyyy-MM-dd HH:mm') }
        $m = ''; if ($o.whenChanged) { $m = $o.whenChanged.ToString('yyyy-MM-dd HH:mm') }
        [pscustomobject]@{
            G = $o.objectGUID.ToString(); N = $o.Name; D = $o.DistinguishedName
            Ds = [string]$o.Description; C = $c; M = $m
            P = [bool]$o.ProtectedFromAccidentalDeletion
        }
    })
    'OK:' + (ConvertTo-Json -InputObject $r -Compress)
"""

_OBJECTS = r"""
    $base = __BASE__
    $objs = Get-ADObject @sp -SearchBase $base -SearchScope Subtree -ResultPageSize 2000 `
        -LDAPFilter '(|(&(objectCategory=person)(objectClass=user))(objectCategory=computer))'
    $r = @(foreach ($o in $objs) {
        if ($o.ObjectClass -eq 'computer') { 'c|' + $o.DistinguishedName } else { 'u|' + $o.DistinguishedName }
    })
    'OK:' + (ConvertTo-Json -InputObject $r -Compress)
"""

_LOOKUP = r"""
    $ids = @(__IDS__)
    $r = @(foreach ($g in $ids) {
        try {
            $o = Get-ADObject @sp -Identity $g
            [pscustomobject]@{ G = $g; F = $true; N = $o.Name; D = $o.DistinguishedName; K = [string]$o.ObjectClass }
        } catch {
            [pscustomobject]@{ G = $g; F = $false; N = ''; D = ''; K = '' }
        }
    })
    'OK:' + (ConvertTo-Json -InputObject $r -Compress)
"""

_DCS = r"""
    $r = @(Get-ADDomainController @sp -Filter * | ForEach-Object { [string]$_.HostName } | Sort-Object)
    'OK:' + (ConvertTo-Json -InputObject $r -Compress)
"""

_OU_TREE = r"""
    $d = Get-ADDomain @sp
    $ous = Get-ADOrganizationalUnit @sp -Filter * -SearchBase $d.DistinguishedName -SearchScope Subtree
    $r = @(foreach ($o in $ous) { [pscustomobject]@{ N = $o.Name; D = $o.DistinguishedName } })
    'OK:' + (ConvertTo-Json -InputObject @{ Root = $d.DistinguishedName; DNS = $d.DNSRoot; OUs = $r } -Compress -Depth 4)
"""


class ADService:
    """Thin wrapper over PowerShell ActiveDirectory cmdlets."""

    def get_domain(self, server=""):
        """-> {Root, DNS}"""
        return execute(_DOMAIN, server)

    def get_ous(self, base, server=""):
        """-> [{G, N, D, Ds, C, M, P}] for every OU under base (subtree)."""
        return execute(_OUS.replace("__BASE__", ps_str(base)), server)

    def get_user_computer_dns(self, base, server=""):
        """-> ["u|<dn>", "c|<dn>", ...] for every user and computer under base."""
        return execute(_OBJECTS.replace("__BASE__", ps_str(base)), server)

    def lookup_guids(self, guids, server=""):
        """-> [{G, F(found), N, D, K(objectClass)}] searched in the whole domain."""
        ids = ",".join(ps_str(g) for g in guids) or "''"
        return execute(_LOOKUP.replace("__IDS__", ids), server)

    def get_domain_controllers(self, server=""):
        """-> ["dc1.domain", ...]"""
        return execute(_DCS, server)

    def get_ou_tree(self, server=""):
        """-> {Root, DNS, OUs: [{N, D}]} for the whole domain."""
        ok, data = execute(_OU_TREE, server)
        if ok and isinstance(data.get("OUs"), dict):
            data["OUs"] = [data["OUs"]]
        return ok, data
