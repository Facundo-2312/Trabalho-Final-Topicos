"""Captura de vídeo para a interface do LivreMente."""


class CapturaCamera:
	def __init__(self, indice=0):
		import cv2

		self.cv2 = cv2
		self._captura = cv2.VideoCapture(indice, cv2.CAP_DSHOW)
		if not self._captura.isOpened():
			self._captura.release()
			self._captura = cv2.VideoCapture(indice)
		if not self._captura.isOpened():
			self._captura.release()
			raise RuntimeError(
				"Não foi possível abrir a câmera. "
				"Feche outros aplicativos que possam estar usando-a."
			)
		self._captura.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
		self._captura.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

	def ler(self):
		return self._captura.read()

	def fechar(self):
		self._captura.release()
