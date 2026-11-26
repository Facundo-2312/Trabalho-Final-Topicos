"""Detecção facial e posição normalizada do nariz com MediaPipe."""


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

	def detectar_posicao(self, imagem_rgb):
		resultado = self._face_mesh.process(imagem_rgb)
		if not resultado.multi_face_landmarks:
			return None

		puntos = resultado.multi_face_landmarks[0].landmark
		nariz = puntos[1]
		cara_izquierda = puntos[234]
		cara_derecha = puntos[454]
		frente = puntos[10]
		menton = puntos[152]
		ancho = abs(cara_derecha.x - cara_izquierda.x)
		alto = abs(menton.y - frente.y)
		if ancho == 0 or alto == 0:
			return None

		centro_x = (cara_izquierda.x + cara_derecha.x) / 2
		centro_y = (frente.y + menton.y) / 2
		return (nariz.x - centro_x) / ancho, (nariz.y - centro_y) / alto

	def fechar(self):
		self._face_mesh.close()
