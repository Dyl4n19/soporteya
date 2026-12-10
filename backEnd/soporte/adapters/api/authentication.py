from django.conf import settings
from django.http import HttpResponse, JsonResponse
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


def login_locked(request, original_response, credentials):
    message = "Demasiados intentos de acceso. Vuelve a intentarlo más tarde."
    from auditoria.registro import registrar

    username = str(credentials.get("username") or credentials.get("user") or "")[:150]
    registrar("LOGIN_BLOQUEADO", "usuario", actor={
        "usuario_id": None, "usuario": username or "Anónimo", "rol": "SIN_ROL",
    })
    if request.path_info.startswith("/api/"):
        response = JsonResponse({"message": message, "field": None}, status=429)
    else:
        response = HttpResponse(message, status=429, content_type="text/plain; charset=utf-8")
    response["Retry-After"] = str(int(settings.AXES_COOLOFF_TIME.total_seconds()))
    return response


class CookieTokenAuthentication(TokenAuthentication):
    def authenticate(self, request):
        token = request.COOKIES.get(settings.TOKEN_COOKIE_NAME)
        if token:
            result = self.authenticate_credentials(token)
        else:
            result = super().authenticate(request)
        if result is not None:
            SessionAuthentication().enforce_csrf(request)
            from soporteya_project.sesiones import MENSAJE_VENCIMIENTO, comprobar_acceso

            user, credential = result
            state = comprobar_acceso(request._request, user, credential.key, "token",
                                    renovar=request.path != "/api/auth/admin-session/")
            if state is None:
                raise AuthenticationFailed(MENSAJE_VENCIMIENTO)
        return result

