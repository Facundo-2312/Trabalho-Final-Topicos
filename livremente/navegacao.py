"""Converte deslocamentos faciais em direções de navegação."""


def interpretar_movimento(deslocamento_x, deslocamento_y, limiar=0.16):
	"""Retorna a direção dominante ou None se a cabeça estiver centralizada."""
	if max(abs(deslocamento_x), abs(deslocamento_y)) < limiar:
		return None

	if abs(deslocamento_x) >= abs(deslocamento_y):
		return "direita" if deslocamento_x > 0 else "esquerda"
	return "baixo" if deslocamento_y > 0 else "cima"


def indice_seguinte(indice_atual, quantidade, direcao):
	"""Calcula o próximo índice em uma lista circular."""
	if quantidade < 1:
		return None
	if indice_atual < 0 or indice_atual >= quantidade:
		indice_atual = 0
	if direcao in (1, "direita", "baixo"):
		incremento = 1
	else:
		incremento = -1
	return (indice_atual + incremento) % quantidade
