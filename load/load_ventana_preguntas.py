from PyQt5 import QtWidgets, uic, QtCore
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

from load.load_ventana_resultados import Load_ventana_resultados

class Load_ventana_preguntas(QtWidgets.QDialog):
    def __init__(self, preguntas, respuestas_c, llm):
        super().__init__()
        uic.loadUi("interfaces/ventana_preguntas.ui", self)
        self.show()

        #self.setWindowFlag(QtCore.Qt.FramelessWindowHint)

       #self.boton_salir.clicked.connect(lambda: self.close())

        self.frame_superior.mouseMoveEvent = self.mover_ventana

        self.preguntas = preguntas
        self.respuestas_c = respuestas_c
        self.llm = llm

        self.label_pregunta1.setText(self.preguntas[0])
        self.label_pregunta2.setText(self.preguntas[1])
        self.label_pregunta3.setText(self.preguntas[2])
        self.label_pregunta4.setText(self.preguntas[3])
        self.label_pregunta5.setText(self.preguntas[4])

        self.boton_enviar.clicked.connect(self.evaluar_respuestas)

    def evaluar_respuestas(self):
        respuestas_usuario = [
            self.lineEdit_respuesta1.text().strip(),
            self.lineEdit_respuesta2.text().strip(),
            self.lineEdit_respuesta3.text().strip(),
            self.lineEdit_respuesta4.text().strip(),
            self.lineEdit_respuesta5.text().strip()
        ]

        if "" in respuestas_usuario:
            QtWidgets.QMessageBox.warning(self, "¡Faltan por responder!", "Por favor responda todas las preguntas.")
            return

        template_eval = """
        Compara la respuesta del usuario con la respuesta correcta.
        Responde SOLO con "Correcta" o "Incorrecta".

        Pregunta: {pregunta}
        Respuesta correcta: {correcta}
        Respuesta del usuario: {usuario}
        Evaluación:
        """
        prompt_eval = PromptTemplate.from_template(template_eval)
        chain_eval = prompt_eval | self.llm | StrOutputParser()

        correctas = 0
        detalles = []

        for i in range(5):
            evaluacion = chain_eval.invoke({
                "pregunta": self.preguntas[i],
                "correcta": self.respuestas_c[i],
                "usuario": respuestas_usuario[i]
            }).strip()

            es_correcta = "Correcta" in evaluacion
            if es_correcta:
                correctas += 1

            detalles.append(
                f"Pregunta {i+1}:\n{self.preguntas[i]}\n"
                f"Tu respuesta: {respuestas_usuario[i]}\n"
                f"Respuesta correcta: {self.respuestas_c[i]}\n"
                f"Evaluación: {evaluacion}\n"
                f"{'-'*40}"
            )

        calificacion = (correctas / 5) * 10
        texto_final = (
            f"¡Haz completado la evaluación exitosamente!\n\n"
            f"Respuestas correctas: {correctas} de 5\n"
            f"Calificación: {calificacion:.1f} / 10\n\n"
            f"Detalles:\n\n" + "\n\n".join(detalles)
        )

        self.ventana_resultados = Load_ventana_resultados(texto_final)
        self.ventana_resultados.exec_()
        self.close()


    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.clickPosition = event.globalPos()

    def mover_ventana(self, event):
        if event.buttons() == QtCore.Qt.LeftButton:
            self.move(self.pos() + event.globalPos() - self.clickPosition)
            self.clickPosition = event.globalPos()
            event.accept()