"""Conservative fallback for robbery subtypes absent from CVP scenarios."""
import unicodedata

CERTAIN_CVP_NAMES = frozenset({
    'ROUBO DE VEICULO MOTO',
    'ROUBO DE VEICULO MOTO DE APLICATIVO',
    'ROUBO DE VEICULO BICICLETA',
    'ROUBO DE VEICULO BICICLETA DE APLICATIVO',
})


def is_certain_cvp(name):
    text = ' '.join(str(name or '').upper().split())
    text = ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')
    # Existing source rows have a replacement character in VEÍCULO.
    return text in CERTAIN_CVP_NAMES or text.replace('VE\ufffdCULO', 'VEICULO') in CERTAIN_CVP_NAMES


def classify_event(event_type, name, cvli_ids, cvp_ids):
    try:
        event_type = int(event_type)
    except (ValueError, TypeError):
        event_type = None
    if event_type in cvli_ids:
        return 'cvli'
    if event_type in cvp_ids or is_certain_cvp(name):
        return 'cvp'
    return 'crime'
