from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt,QTimer
import os
import sys
from programUI import Ui_MainWindow
import pandas as pd
import random

# CSV dosyaları her zaman programın yanında aranır (program nereden başlatılırsa başlatılsın).
# Exe olarak çalışırken (PyInstaller) exe dosyasının bulunduğu klasör kullanılır.
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

WORD_COLUMNS = ["Id","Language","Type","Foreign word","Translated word","Description","Chosen word","Group"]
LANGUAGE_COLUMNS = ["Id","Language"]
GROUP_COLUMNS = ["Id","Group"]

WORD_TYPES = [("noun","Noun"),("verb","Verb"),("adjective","Adjective"),("adverb","Adverb"),("other","Other")]

NO_GROUP = "Non-Group"
ALL_GROUPS = "All groups"
ALL_TOPICS = "All of the topics"
EMPTY_DESCRIPTION = "unfilled"


def csvPath(name):
    return os.path.join(BASE_DIR, name)


def normalizeText(text):
    # Cevap ve tekrar kontrollerinde büyük/küçük harf ve fazla boşluk önemsenmez.
    # Türkçe I/ı/İ/i farkı da yok sayılır ("KOLAYLAŞTIRMAK" == "kolaylaştırmak").
    text = " ".join(str(text).split()).casefold()
    return text.replace("i\u0307", "i").replace("ı", "i")


class mainWindow(QMainWindow):
    def __init__(self):
        QMainWindow.__init__(self)

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.exWordList = pd.DataFrame(columns=WORD_COLUMNS)
        self.randIndex = -1
        self.trueCount = 0
        self.falseCount = 0
        self.passCount = 0
        self.ui.exerciseFrame.setEnabled(False)
        self.wordFrameList = [self.ui.word1Frame,self.ui.word2Frame,self.ui.word3Frame,self.ui.word4Frame,self.ui.word5Frame]
        self.wordFrameListIndexs = [0,5]

        self.exerciseTimer = QTimer()
        self.exerciseTimer.timeout.connect(self.exerciseTimerFonk)

        # "Sadece seçilen kelimeler" seçeneği, Start butonunun üstüne
        self.exerciseChosenCheck = QCheckBox("Only chosen words", self.ui.exerciseSettingsFrame)
        self.exerciseChosenCheck.setGeometry(70, 360, 180, 25)

        self.ui.newLanguageButton.clicked.connect(self.newLanguageButton)
        self.ui.newGroupButton.clicked.connect(self.newGroupButton)
        self.ui.newLanguageText.returnPressed.connect(self.newLanguageButton)
        self.ui.newGroupText.returnPressed.connect(self.newGroupButton)

        for prefix, wType in WORD_TYPES:
            getattr(self.ui, prefix + "WordAddButton").clicked.connect(lambda _=False, p=prefix, t=wType: self.addWord(p, t))
            foreignEdit = getattr(self.ui, prefix + "ForeignWord")
            translatedEdit = getattr(self.ui, prefix + "TranslatedWord")
            descriptionEdit = getattr(self.ui, prefix + "Description")
            foreignEdit.returnPressed.connect(lambda e=translatedEdit: e.setFocus())
            translatedEdit.returnPressed.connect(lambda e=descriptionEdit: e.setFocus())

        self.ui.exerciseStartButton.clicked.connect(self.startButton)
        self.ui.exerciseAnswerButton.clicked.connect(self.answerButton)
        self.ui.exerciseFinishButton.clicked.connect(lambda: self.exerciseFinished())
        self.ui.exerciseAnswerLineEdit.returnPressed.connect(self.answerButton)

        self.ui.downButton.clicked.connect(self.downButton)
        self.ui.upButton.clicked.connect(self.upButton)

        self.ldf = self.readCsv("languages.csv", LANGUAGE_COLUMNS)
        self.gdf = self.readCsv("groups.csv", GROUP_COLUMNS)
        self.wdf = self.readCsv("words.csv", WORD_COLUMNS)
        self.wdf["Chosen word"] = self.wdf["Chosen word"].astype(str).str.strip().str.lower().isin(["true","1"])

        self.setupLists()
        self.setupFilters()
        self.addContexts()
        self.addModes()

        self.viewDf = self.wdf
        self.applyFilters(resetPage=True)

    # ---------------- CSV ----------------

    def readCsv(self, name, columns):
        try:
            df = pd.read_csv(csvPath(name), encoding="utf-8-sig", sep=";", dtype=str, keep_default_na=False)
        except FileNotFoundError:
            return pd.DataFrame({c: [] for c in columns}).astype({"Id": int})
        except Exception as e:
            # Bozuk dosyanın üstüne yazıp veriyi kaybetmemek için programı durdur
            QMessageBox.critical(None, "File Error", f"{name} could not be read:\n{e}")
            raise SystemExit(1)

        for c in columns:
            if c not in df.columns:
                df[c] = ""
        df = df[columns].copy()

        ids = pd.to_numeric(df["Id"], errors="coerce")
        if ids.isna().any() or not ids.is_unique:
            # Eksik ya da tekrarlanan Id varsa yeniden numarala (Id'ler sadece program içinde kullanılır)
            df["Id"] = range(len(df))
            self.saveCsv(df, name)
        else:
            df["Id"] = ids.astype(int)
        return df

    def saveCsv(self, df, name):
        try:
            df.to_csv(csvPath(name), encoding="utf-8-sig", index=False, sep=";")
            return True
        except OSError as e:
            self.warning("Save Error", f"{name} could not be saved. If it is open in another program (e.g. Excel), close it and try again.\n\n{e}")
            return False

    def saveWords(self):
        return self.saveCsv(self.wdf, "words.csv")

    @staticmethod
    def nextId(df):
        # Silinen kayıtlardan sonra da çakışmayan bir Id üret
        if len(df) == 0:
            return 0
        return int(df["Id"].max()) + 1

    # ---------------- Listeler ve filtreler ----------------

    def setupLists(self):
        languages = list(self.ldf["Language"])
        groups = list(self.gdf["Group"])
        self.ui.languageList.addItems(languages)
        self.ui.exerciseLanguageList.addItems(languages)
        self.ui.groupList.addItems(groups)
        self.ui.exerciseGroupList.setItemText(0, ALL_GROUPS)
        self.ui.exerciseGroupList.addItems([NO_GROUP] + groups)

    def setupFilters(self):
        self.ui.languageFilter.addItems(list(self.ldf["Language"]))
        self.ui.languageFilter_2.addItems([NO_GROUP] + list(self.gdf["Group"]))
        self.ui.typeFilter.setItemText(5, "Other")
        self.ui.lineEdit.setPlaceholderText("Search a word")

        for w in [self.ui.lineEdit, self.ui.wordSearchButton, self.ui.searchLine, self.ui.filterLabel,
                  self.ui.languageFilter, self.ui.languageFilter_2, self.ui.typeFilter, self.ui.chosenFilter]:
            w.setEnabled(True)

        self.ui.lineEdit.textChanged.connect(lambda _: self.applyFilters(resetPage=True))
        self.ui.lineEdit.returnPressed.connect(lambda: self.applyFilters(resetPage=True))
        self.ui.wordSearchButton.clicked.connect(lambda: self.applyFilters(resetPage=True))
        for combo in [self.ui.languageFilter, self.ui.languageFilter_2, self.ui.typeFilter, self.ui.chosenFilter]:
            combo.currentIndexChanged.connect(lambda _: self.applyFilters(resetPage=True))

    def applyFilters(self, resetPage=False):
        df = self.wdf
        search = normalizeText(self.ui.lineEdit.text())
        if search:
            mask = df["Foreign word"].map(normalizeText).str.contains(search, regex=False) | \
                   df["Translated word"].map(normalizeText).str.contains(search, regex=False)
            df = df[mask]
        if self.ui.languageFilter.currentIndex() > 0:
            df = df[df["Language"] == self.ui.languageFilter.currentText()]
        if self.ui.languageFilter_2.currentIndex() > 0:
            df = df[df["Group"] == self.ui.languageFilter_2.currentText()]
        if self.ui.typeFilter.currentIndex() > 0:
            df = df[df["Type"] == self.ui.typeFilter.currentText()]
        if self.ui.chosenFilter.currentIndex() == 1:
            df = df[df["Chosen word"] == True]
        elif self.ui.chosenFilter.currentIndex() == 2:
            df = df[df["Chosen word"] == False]

        self.viewDf = df.reset_index(drop=True)
        if resetPage:
            self.wordFrameListIndexs[0] = 0
        self.refreshWordList()

    # ---------------- Kelime listesi (sayfalama) ----------------

    def setWordLayout(self,idW):
        row = self.viewDf.iloc[idW]
        return WordLayout(row["Foreign word"],row["Language"],row["Type"],row["Chosen word"],row["Translated word"],row["Description"],self.wordDeleted,row["Id"],self.wordChosenChanged)

    def refreshWordList(self):
        # Sayfa başlangıcını geçerli aralıkta tut, bitişi en fazla 5 satır olacak şekilde hesapla
        pageSize = len(self.wordFrameList)
        total = len(self.viewDf)
        start = self.wordFrameListIndexs[0]
        if start >= total:
            start = max(0, ((total - 1) // pageSize) * pageSize)
        end = min(start + pageSize, total)
        self.clearWordList()
        self.wordFrameListIndexs = [start, end]
        self.resetWordList(start, end)

    def clearWordList(self):
        for frame in self.wordFrameList:
            old_layout = frame.layout()
            if old_layout != None:
                while old_layout.count():
                    item = old_layout.takeAt(0)
                    widget = item.widget()
                    if widget != None:
                        widget.setParent(None)
                QWidget().setLayout(old_layout)

    def resetWordList(self,idS,idF):
        for i, wordIndex in enumerate(range(idS,idF)):
            self.wordFrameList[i].setLayout(self.setWordLayout(wordIndex))

    def downButton(self):
        if self.wordFrameListIndexs[0] + len(self.wordFrameList) >= len(self.viewDf):
            return
        self.wordFrameListIndexs[0] += len(self.wordFrameList)
        self.refreshWordList()

    def upButton(self):
        if self.wordFrameListIndexs[0] == 0:
            return
        self.wordFrameListIndexs[0] = max(0, self.wordFrameListIndexs[0] - len(self.wordFrameList))
        self.refreshWordList()

    # ---------------- Dil / grup / kelime ekleme ----------------

    def newLanguageButton(self):
        language = self.ui.newLanguageText.text().strip()
        if language == "":
            return
        reserved = [normalizeText(x) for x in list(self.ldf["Language"]) + [self.ui.languageList.itemText(0)]]
        if normalizeText(language) in reserved:
            self.preAddedLanguage()
            self.ui.newLanguageText.setText("")
            return

        self.ldf.loc[len(self.ldf)] = pd.Series({"Id":self.nextId(self.ldf),"Language":language})
        self.saveCsv(self.ldf, "languages.csv")
        self.ui.languageList.addItem(language)
        self.ui.exerciseLanguageList.addItem(language)
        self.ui.languageFilter.addItem(language)
        self.ui.newLanguageText.setText("")

    def newGroupButton(self):
        group = self.ui.newGroupText.text().strip()
        if group == "":
            return
        reserved = [normalizeText(x) for x in list(self.gdf["Group"]) + [NO_GROUP, ALL_GROUPS]]
        if normalizeText(group) in reserved:
            self.preAddedGroup()
            self.ui.newGroupText.setText("")
            return

        self.gdf.loc[len(self.gdf)] = pd.Series({"Id":self.nextId(self.gdf),"Group":group})
        self.saveCsv(self.gdf, "groups.csv")
        self.ui.groupList.addItem(group)
        self.ui.exerciseGroupList.addItem(group)
        self.ui.languageFilter_2.addItem(group)
        self.ui.newGroupText.setText("")

    def addWord(self, prefix, wType):
        foreignEdit = getattr(self.ui, prefix + "ForeignWord")
        translatedEdit = getattr(self.ui, prefix + "TranslatedWord")
        descriptionEdit = getattr(self.ui, prefix + "Description")
        chosenCheck = getattr(self.ui, prefix + "ChosenCheck")

        if self.ui.languageList.currentIndex() == 0:
            self.unselectedLanguage()
            return

        foreignWord = foreignEdit.text().strip()
        translatedWord = translatedEdit.text().strip()
        if foreignWord == "" or translatedWord == "":
            self.incomplateFilling()
            return

        language = self.ui.languageList.currentText()
        description = descriptionEdit.toPlainText().strip() or EMPTY_DESCRIPTION
        group = self.ui.groupList.currentText()
        chosen = chosenCheck.isChecked()

        # Kelime reddedilirse kutular temizlenmez, kullanıcı düzeltebilir
        if self.checkSameWord(lan=language, fWord=foreignWord, tWord=translatedWord):
            return

        self.wdf.loc[len(self.wdf)] = pd.Series({"Id":self.nextId(self.wdf),"Language":language,"Type":wType,"Foreign word":foreignWord,"Translated word":translatedWord,"Description":description,"Chosen word":chosen,"Group":group})
        self.saveWords()

        foreignEdit.setText("")
        translatedEdit.setText("")
        descriptionEdit.setText("")
        chosenCheck.setChecked(False)
        foreignEdit.setFocus()

        self.applyFilters(resetPage=False)

    def checkSameWord(self,lan,fWord,tWord):
        same = (self.wdf["Language"] == lan) & \
               (self.wdf["Foreign word"].map(normalizeText) == normalizeText(fWord)) & \
               (self.wdf["Translated word"].map(normalizeText) == normalizeText(tWord))
        if same.any():
            self.sameWord()
            return True
        return False

    def wordDeleted(self,wordLayout: 'WordLayout'):
        self.wdf.drop(self.wdf.index[(self.wdf["Id"] == wordLayout.wID)],inplace=True)
        self.wdf.reset_index(drop=True,inplace=True)
        self.saveWords()
        self.applyFilters(resetPage=False)

    def wordChosenChanged(self,wID,checked):
        # Bellekteki tabloyu güncelle; böylece sonraki kayıtlar bu değişikliği ezmez
        self.wdf.loc[self.wdf["Id"] == wID,"Chosen word"] = checked
        self.saveWords()

    # ---------------- Mesajlar ----------------

    def warning(self, title, text):
        msg = QMessageBox(self)
        msg.setWindowTitle(title)
        msg.setText(text)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.exec_()

    def incomplateFilling(self):
        self.warning("Incomplete Filling","You have to fill foreign word and translated word!")

    def unselectedLanguage(self):
        self.warning("Unselected Language","You have to choose a language above!")

    def preAddedLanguage(self):
        self.warning("Pre Added Language","You have already added this language!")

    def preAddedGroup(self):
        self.warning("Pre Added Group","You have already added this group!")

    def unselectedSettings(self):
        self.warning("Unselected Settings","You have to set exercise above!")

    def sameWord(self):
        self.warning("Same Word","This word is already in the list!")

    def emptyList(self):
        self.warning("Empty List","There is no word matching these settings!")

    # ---------------- Egzersiz ----------------

    def addContexts(self):
        self.ui.exerciseContextList.addItems([t for _, t in WORD_TYPES] + [ALL_TOPICS])

    def addModes(self):
        self.ui.exerciseModeList.addItems(["Random","Hurry"])

    def buildExerciseList(self):
        df = self.wdf[self.wdf["Language"] == self.ui.exerciseLanguageList.currentText()]
        context = self.ui.exerciseContextList.currentText()
        if context != ALL_TOPICS:
            df = df[df["Type"] == context]
        group = self.ui.exerciseGroupList.currentText()
        if group != ALL_GROUPS:
            df = df[df["Group"] == group]
        if self.exerciseChosenCheck.isChecked():
            df = df[df["Chosen word"] == True]
        return df.reset_index(drop=True).copy()

    def startButton(self):
        if self.ui.exerciseLanguageList.currentIndex() == 0 or self.ui.exerciseModeList.currentIndex() == 0 or self.ui.exerciseContextList.currentIndex() == 0:
            self.unselectedSettings()
            return

        self.exWordList = self.buildExerciseList()
        if len(self.exWordList) == 0:
            self.emptyList()
            return

        self.resetScores()
        self.ui.exerciseSettingsFrame.setEnabled(False)
        self.ui.exerciseFrame.setEnabled(True)
        self.ui.exerciseAnswerLineEdit.setFocus()
        match self.ui.exerciseModeList.currentText():
            case "Random":
                self.modeRandom()
            case "Hurry":
                self.modeHurry()

    def modeRandom(self):
        self.modeRandomStep()

    def modeRandomStep(self):
        if len(self.exWordList) == 0:
            self.exerciseFinished()
            return
        self.randIndex = random.randint(0,len(self.exWordList)-1)
        row = self.exWordList.iloc[self.randIndex]
        self.ui.exerciseChosenWord.setText(str(row["Foreign word"]))
        description = str(row["Description"])
        if description.strip() == "" or description == EMPTY_DESCRIPTION:
            description = "Unfilled"
        self.ui.exerciseWordsDescription.setText(description)

    def modeHurry(self):
        self.ui.timeBar.setValue(100)
        self.exerciseTimer.start(400)
        self.modeHurryStep()

    def exerciseTimerFonk(self):
        if self.ui.timeBar.value() > 0:
            self.ui.timeBar.setValue(max(0, self.ui.timeBar.value() - 4))
        else:
            self.statusBar().showMessage("Time is up!", 5000)
            self.exerciseFinished()

    def modeHurryStep(self):
        self.modeRandomStep()

    def answerButton(self):
        if self.randIndex < 0 or len(self.exWordList) == 0:
            return
        correct = str(self.exWordList.iloc[self.randIndex]["Translated word"])
        answer = self.ui.exerciseAnswerLineEdit.text()
        if answer.strip() == "":
            self.passCount+=1
            self.statusBar().showMessage(f"Passed. Correct answer: {correct}", 5000)
        elif normalizeText(answer) == normalizeText(correct):
            self.trueCount+=1
            self.statusBar().showMessage("Correct!", 3000)
        else:
            self.falseCount+=1
            self.statusBar().showMessage(f"Wrong. Correct answer: {correct}", 5000)
        self.updateScores()

        self.ui.exerciseAnswerLineEdit.setText("")
        self.exWordList.drop(self.exWordList.index[self.randIndex],inplace=True)
        self.exWordList.reset_index(drop=True,inplace=True)
        match self.ui.exerciseModeList.currentText():
            case "Random":
                self.modeRandomStep()
            case "Hurry":
                self.ui.timeBar.setValue(100)
                self.modeHurryStep()

    def updateScores(self):
        for label, value in [(self.ui.exerciseTrueScore, self.trueCount),(self.ui.exerciseFalseScore, self.falseCount),(self.ui.exercisePassScore, self.passCount)]:
            label.setText(str(value))
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def resetScores(self):
        self.trueCount = 0
        self.falseCount = 0
        self.passCount = 0
        self.updateScores()

    def exerciseFinished(self):
        # Önce zamanlayıcıyı durdur ki mesaj kutusu açıkken tekrar tetiklenmesin
        if self.exerciseTimer.isActive(): self.exerciseTimer.stop()
        answered = self.trueCount + self.falseCount + self.passCount
        if answered > 0:
            msg = QMessageBox(self)
            msg.setWindowTitle("Exercise Finished")
            msg.setText(f"True : {self.trueCount}\nFalse : {self.falseCount}\nPass : {self.passCount}")
            msg.setIcon(QMessageBox.Icon.Information)
            msg.exec_()

        self.exWordList = pd.DataFrame(columns=WORD_COLUMNS)
        self.randIndex = -1
        self.resetScores()
        self.ui.exerciseChosenWord.setText("")
        self.ui.exerciseWordsDescription.setText("")
        self.ui.exerciseAnswerLineEdit.setText("")
        self.ui.exerciseFrame.setEnabled(False)
        self.ui.exerciseSettingsFrame.setEnabled(True)
        self.ui.timeBar.setValue(0)


class lineClass(QFrame):
    def __init__(self):
        QFrame.__init__(self)
        self.setStyleSheet("QFrame{\n"
"    color: rgb(136, 136, 136);\n"
"    border: none;\n"
"    border-left: 3px solid rgb(136, 136, 136);\n"
"}")
        self.setFrameShape(QFrame.VLine)
        self.setFrameShadow(QFrame.Sunken)

class WordLayout(QHBoxLayout):
    def __init__(self,word,language,wType,chosen,tWord,dWord,deletefunc,wID,chosenfunc):
        QHBoxLayout.__init__(self)

        self.wordLabel = QLabel(str(word))
        self.wordLabel.setMinimumWidth(100)
        self.wordLabel.setMaximumWidth(100)

        self.languageLabel = QLabel(str(language))
        self.languageLabel.setMinimumWidth(100)
        self.languageLabel.setMaximumWidth(100)

        self.typeLabel = QLabel(str(wType))
        self.typeLabel.setMinimumWidth(100)
        self.typeLabel.setMaximumWidth(100)

        self.tWordLabel = QLabel(str(tWord))
        self.tWordLabel.setMinimumWidth(100)
        self.tWordLabel.setMaximumWidth(100)

        self.dWordLabel = QLabel(str(dWord))
        self.dWordLabel.setMinimumWidth(200)
        self.dWordLabel.setMaximumWidth(200)

        self.cWordCheckBox = QCheckBox("Chosen")
        self.cWordCheckBox.setChecked(bool(chosen))
        self.cWordCheckBox.setMinimumWidth(100)
        self.cWordCheckBox.setMaximumWidth(100)
        self.cWordCheckBox.stateChanged.connect(self.changeChosen)


        self.deleteButton = QPushButton("Delete")
        self.deleteButton.setMinimumWidth(100)
        self.deleteButton.setMaximumWidth(100)
        self.deleteButton.setStyleSheet("QPushButton{\n"
"    background-color: rgb(255, 255, 255);\n"
"}\n"
"QPushButton::hover{\n"
"    background-color: rgb(229, 229, 229);\n"
"}"
"QPushButton::pressed{\n"
"background-color: rgb(191, 191, 191);\n"
"}")
        self.deleteButton.clicked.connect(self.deleteWord)
        self.wID = wID

        self.addWidget(self.wordLabel)
        self.addWidget(lineClass())
        self.addWidget(self.tWordLabel)
        self.addWidget(lineClass())
        self.addWidget(self.dWordLabel)
        self.addWidget(lineClass())
        self.addWidget(self.languageLabel)
        self.addWidget(lineClass())
        self.addWidget(self.typeLabel)
        self.addWidget(lineClass())
        self.addWidget(self.cWordCheckBox)
        self.addWidget(lineClass())
        self.addWidget(self.deleteButton)

        self.deleteFunc = deletefunc
        self.chosenFunc = chosenfunc

    def deleteWord(self):
        msg = QMessageBox()
        msg.setWindowTitle("Delete Word")
        msg.setText("Are you sure to delete this word?")
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        x = msg.exec_()
        if x == QMessageBox.StandardButton.Yes:
            self.deleteFunc(self)

    def changeChosen(self,state):
        self.chosenFunc(self.wID, state == Qt.CheckState.Checked)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = mainWindow()
    win.show()
    sys.exit(app.exec_())
