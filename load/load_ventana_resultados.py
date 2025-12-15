from PyQt5 import QtWidgets, uic, QtCore


class Load_ventana_resultados(QtWidgets.QDialog):
    def __init__(self, texto_resultados):
        super().__init__()
        uic.loadUi("interfaces/ventana_resultados.ui", self)
        self.show()

        #self.setWindowFlag(QtCore.Qt.FramelessWindowHint)

        self.frame_superior.mouseMoveEvent = self.mover_ventana
        self.textEdit_resultados.setPlainText(texto_resultados)
        self.boton_regresar.clicked.connect(self.regresar)

    def regresar(self):
        from load.load_ventana_principal import Load_ventana_principal
    
        if hasattr(Load_ventana_principal, 'prin_Re'):
            principal = Load_ventana_principal.prin_Re
            principal.show()
            principal.raise_()
            principal.activateWindow()
        else:
            principal = Load_ventana_principal()
            principal.show()
    
        self.close() 

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.clickPosition = event.globalPos()

    def mover_ventana(self, event):
        if event.buttons() == QtCore.Qt.LeftButton:
            self.move(self.pos() + event.globalPos() - self.clickPosition)
            self.clickPosition = event.globalPos()
            event.accept()