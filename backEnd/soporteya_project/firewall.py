import logging
from ipaddress import IPv6Address, IPv6Network, ip_address, ip_network

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.http import JsonResponse
from django.utils.cache import add_never_cache_headers


logger = logging.getLogger("soporteya.firewall")


def parse_networks(setting, value):
    networks = []
    try:
        for item in value.split(","):
            entry = item.strip()
            if not entry:
                continue
            network = ip_network(entry)
            if isinstance(network, IPv6Network) and network.network_address.ipv4_mapped is not None:
                network = ip_network((network.network_address.ipv4_mapped, network.prefixlen - 96))
            networks.append(network)
    except ValueError as error:
        raise ImproperlyConfigured(f"{setting} requiere direcciones IP o redes CIDR válidas.") from error
    return tuple(networks)


def parse_address(value):
    if not isinstance(value, str) or "%" in value:
        raise ValueError("Dirección IP inválida")
    address = ip_address(value.strip())
    if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
        return address.ipv4_mapped
    return address


def client_ip_for_axes(request):
    return getattr(request, "firewall_client_ip", None)


def deny_access(reason, address=None):
    logger.warning("Firewall: %s (IP %s)", reason, address or "-")
    response = JsonResponse({"message": "Acceso denegado por la política de red", "field": None}, status=403)
    add_never_cache_headers(response)
    return response


class FirewallMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        forwarded_ip = request.META.pop("HTTP_X_REAL_IP", None)
        forwarded_proto = request.META.pop("HTTP_X_FORWARDED_PROTO", None)
        try:
            peer = parse_address(request.META.get("REMOTE_ADDR"))
            client = peer
            if any(peer in network for network in settings.FIREWALL_TRUSTED_PROXIES):
                client = parse_address(forwarded_ip)
                if forwarded_proto in ("http", "https"):
                    request.META["HTTP_X_FORWARDED_PROTO"] = forwarded_proto
        except ValueError:
            return deny_access("origen de la conexión indeterminado")

        if any(client in network or peer in network for network in settings.FIREWALL_DENY_NETWORKS):
            return deny_access("red bloqueada", client)
        path = request.path_info
        is_admin = path == "/admin" or path.startswith("/admin/")
        if is_admin and not any(client in network for network in settings.FIREWALL_ADMIN_NETWORKS):
            return deny_access("red sin acceso al administrador", client)

        request.firewall_client_ip = str(client)
        response = self.get_response(request)
        if is_admin or path.startswith("/api/"):
            add_never_cache_headers(response)
        return response
