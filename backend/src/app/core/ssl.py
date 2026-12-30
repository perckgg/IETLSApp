import ssl
from backend.src.app.core.config import get_settings

def install_platform_truststore() -> None:
    settings = get_settings()

    if not settings.verify_ssl:
        # Disable SSL verification globally in python process
        try:
            ssl._create_default_https_context = ssl._create_unverified_context
        except AttributeError:
            pass

        original_create_default_context = ssl.create_default_context

        def patched_create_default_context(*args, **kwargs):
            context = original_create_default_context(*args, **kwargs)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            return context

        ssl.create_default_context = patched_create_default_context
        return

    # If verify_ssl is True, try to use truststore for system-level CA certs (ideal for Windows/macOS)
    try:
        import truststore
        truststore.inject_into_ssl()
    except Exception:
        # If another library already initialized SSL contexts, keep startup alive.
        pass

