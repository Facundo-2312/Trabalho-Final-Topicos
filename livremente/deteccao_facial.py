"""Detecção facial e medições da cabeça com MediaPipe."""


class DetectorFacial:
	def __init__(self):
		import mediapipe as mp

		self._face_mesh = mp.solutions.face_mesh.FaceMesh(
			static_image_mode=False,
			max_num_faces=1,
			refine_landmarks=True,
			min_detection_confidence=0.6,
			min_tracking_confidence=0.6,
		)

	def detectar_pontos(self, imagem_rgb):
		resultado = self._face_mesh.process(imagem_rgb)
		if not resultado.multi_face_landmarks:
			return None
		return resultado.multi_face_landmarks[0].landmark

	def detectar_posicao(self, imagem_rgb):
		puntos = self.detectar_pontos(imagem_rgb)
		return self.posicao_cabeca(puntos) if puntos else None

	@staticmethod
	def posicao_cabeca(puntos):
		nariz = puntos[1]
		cara_izquierda = puntos[234]
		cara_derecha = puntos[454]
		frente = puntos[10]
		menton = puntos[152]
		ancho = abs(cara_derecha.x - cara_izquierda.x)
		alto = abs(menton.y - frente.y)
		if ancho < 0.005 or alto < 0.005:
			return None

		centro_x = (cara_izquierda.x + cara_derecha.x) / 2
		centro_y = (frente.y + menton.y) / 2
		return (
			(nariz.x - centro_x) / ancho, (nariz.y - centro_y) / alto,
			centro_x, centro_y, ancho, alto,
		)

	@staticmethod
	def estado_olhos(pontos):
		"""Retorna aberto, fechado, transição ou None quando não há dados confiáveis."""
		if pontos is None or len(pontos) < 478:
			return None
		aberturas = []
		for canto1, canto2, superior, inferior in (
			(33, 133, 159, 145),
			(362, 263, 386, 374),
		):
			largura = abs(pontos[canto2].x - pontos[canto1].x)
			if largura < 0.005:
				return None
			aberturas.append(abs(pontos[inferior].y - pontos[superior].y) / largura)
		if all(abertura <= 0.10 for abertura in aberturas):
			return "fechado"
		if all(abertura >= 0.14 for abertura in aberturas):
			return "aberto"
		return "transição"

	@staticmethod
	def posicao_olhos(pontos):
		"""Retorna a posição média das íris em relação aos contornos dos olhos."""
		if len(pontos) < 478:
			return None
		olhos = []
		for iris, canto1, canto2, superior, inferior in (
			(468, 33, 133, 159, 145),
			(473, 362, 263, 386, 374),
		):
			esquerda = min(pontos[canto1].x, pontos[canto2].x)
			largura = abs(pontos[canto2].x - pontos[canto1].x)
			topo = min(pontos[superior].y, pontos[inferior].y)
			altura = abs(pontos[inferior].y - pontos[superior].y)
			if largura < 0.005 or altura / largura < 0.1:
				return None
			x = (pontos[iris].x - esquerda) / largura
			y = (pontos[iris].y - topo) / altura
			if not (-0.3 <= x <= 1.3 and -0.5 <= y <= 1.5):
				return None
			olhos.append((x, y))
		return (sum(p[0] for p in olhos) / 2, sum(p[1] for p in olhos) / 2)

	def fechar(self):
		self._face_mesh.close()
