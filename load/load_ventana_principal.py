import os
import re
from dotenv import load_dotenv
from PyQt5 import QtWidgets, uic, QtCore
from PyQt5.QtWidgets import QFileDialog
import logging

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import GPT4AllEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.runnables import RunnablePassthrough

from load.load_ventana_preguntas import Load_ventana_preguntas

class Load_ventana_principal(QtWidgets.QDialog):
    def __init__(self):
        super().__init__()
        uic.loadUi("interfaces/ventana_principal.ui", self)
        self.show()

        #self.setWindowFlag(QtCore.Qt.FramelessWindowHint)
        Load_ventana_principal.prin_Re = self

        self.frame_superior.mouseMoveEvent = self.mover_ventana

        logging.getLogger("absl").setLevel(logging.ERROR)
        logging.getLogger("grpc").setLevel(logging.ERROR)
        load_dotenv()
        os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY")

        self.llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.7)

        # Botones
        self.boton_cargar.clicked.connect(self.cargar_pdf)
        self.boton_preguntas.clicked.connect(self.generar_preguntas)
        self.boton_preguntas.setEnabled(False)

        self.pdf_path = None
        self.respuestas_c = []

    def cargar_pdf(self):
        opciones = QFileDialog.Options()
        archivo, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar PDF", "", "Archivos PDF (*.pdf);;Todos los archivos (*)", options=opciones
        )
        if not archivo:
            return

        self.pdf_path = archivo
        nombre_archivo = os.path.basename(self.pdf_path).replace(".pdf", "").replace(" ", "_")
        index_path = f"faiss_index_{nombre_archivo}"

        self.label_archivo.setText("Cargando PDF...")
        QtWidgets.QApplication.processEvents()

        try:
            loader = PyPDFLoader(self.pdf_path)
            pages = loader.load()
            splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
            docs = splitter.split_documents(pages)

            embeddings = GPT4AllEmbeddings(
                model_name="all-MiniLM-L6-v2.gguf2.f16.gguf",
                gpt4all_kwargs={'allow_download': True}
            )

            if os.path.exists(index_path):
                vectorstore = FAISS.load_local(index_path, embeddings, allow_dangerous_deserialization=True)
            else:
                vectorstore = FAISS.from_documents(docs, embeddings)
                vectorstore.save_local(index_path)

            self.retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
            self.context_runnable = self.retriever | (lambda docs: "\n\n".join(doc.page_content for doc in docs))

            template_preguntas = """
            Genera exactamente 5 preguntas de evaluación sobre el contenido del documento.
            Cada pregunta debe ser clara, objetiva y tener una respuesta única basada en el texto.
            Formato estricto:
            1. [Pregunta uno]
            2. [Pregunta dos]
            3. [Pregunta tres]
            4. [Pregunta cuatro]
            5. [Pregunta cinco]

            Contexto: {context}
            """
            prompt_preguntas = ChatPromptTemplate.from_messages([("human", template_preguntas)])
            self.rag_chain_preguntas = {"context": self.context_runnable} | prompt_preguntas | self.llm | StrOutputParser()

            template_respuestas = """
            Proporciona la respuesta correcta y precisa a la siguiente pregunta, basada SOLO en el documento.
            Si no hay información suficiente, responde "No hay información suficiente en el documento".

            Contexto: {context}
            Pregunta: {question}
            Respuesta correcta:
            """
            prompt_respuestas = ChatPromptTemplate.from_messages([("human", template_respuestas)])
            self.rag_chain_respuestas = (
                {"context": self.context_runnable, "question": RunnablePassthrough()}
                | prompt_respuestas
                | self.llm
                | StrOutputParser()
            )

            self.label_archivo.setText(f"PDF cargado: {os.path.basename(self.pdf_path)}")
            self.boton_preguntas.setEnabled(True)

        except Exception as e:
            self.label_archivo.setText(f"Error al cargar: {str(e)}")

    def generar_preguntas(self):
        if not self.pdf_path:
            return

        self.label_archivo.setText("Generando las preguntas...")
        QtWidgets.QApplication.processEvents()

        try:
            preguntas_texto = self.rag_chain_preguntas.invoke("resumen del tema principal del documento")

            preguntas = re.findall(r'^\d+\.\s*(.+)$', preguntas_texto, re.MULTILINE)
            if len(preguntas) != 5:
                raise ValueError(f"Se esperaban 5 preguntas, pero se obtuvieron {len(preguntas)}.")

            self.respuestas_c = []
            for pregunta in preguntas:
                respuesta = self.rag_chain_respuestas.invoke(pregunta).strip()
                self.respuestas_c.append(respuesta)

            #
            self.ventana_preguntas = Load_ventana_preguntas(preguntas, self.respuestas_c, self.llm)
            self.ventana_preguntas.exec_()

        except Exception as e:
            self.label_archivo.setText(f"Error al generar las preguntas: {str(e)}")


    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.clickPosition = event.globalPos()

    def mover_ventana(self, event):
        if event.buttons() == QtCore.Qt.LeftButton:
            self.move(self.pos() + event.globalPos() - self.clickPosition)
            self.clickPosition = event.globalPos()
            event.accept()