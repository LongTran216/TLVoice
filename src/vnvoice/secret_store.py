"""OS credential store; secrets never go into settings.json."""
SERVICE='VNVoice Studio Character Director'

def save_api_key(provider,key):
    import keyring
    if provider not in ('openai','gemini'):
        raise ValueError('Unknown AI provider')
    if not key.strip():
        raise ValueError('Empty API key')
    keyring.set_password(SERVICE,provider,key.strip())

def load_api_key(provider):
    import keyring
    try:
        return keyring.get_password(SERVICE,provider) or ''
    except Exception:
        return ''

def has_api_key(provider):
    return bool(load_api_key(provider))

def delete_api_key(provider):
    import keyring
    keyring.delete_password(SERVICE,provider)
