from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt,QTimer
import sys
from programUI import Ui_MainWindow
import pandas as pd
import random

class mainWindow(QMainWindow):
    def __init__(self):
        QMainWindow.__init__(self)

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.exWordList = []
        self.randIndex = -1
        self.trueCount = 0
        self.falseCount = 0
        self.passCount = 0
        self.ui.exerciseFrame.setEnabled(False)
        self.wordFrameList = [self.ui.word1Frame,self.ui.word2Frame,self.ui.word3Frame,self.ui.word4Frame,self.ui.word5Frame]
        self.wordFrameListIndexs = [0,5]
        
        self.exerciseTimer = QTimer()
        self.exerciseTimer.timeout.connect(self.exerciseTimerFonk)

        self.ui.newLanguageButton.clicked.connect(self.newLanguageButton)
        self.ui.newGroupButton.clicked.connect(self.newGroupButton)
        self.ui.nounWordAddButton.clicked.connect(self.nounButton)
        self.ui.verbWordAddButton.clicked.connect(self.verbButton)
        self.ui.adjectiveWordAddButton.clicked.connect(self.adjectiveButton)
        self.ui.adverbWordAddButton.clicked.connect(self.adverbButton)
        self.ui.otherWordAddButton.clicked.connect(self.otherButton)
        self.ui.exerciseStartButton.clicked.connect(self.startButton)
        self.ui.exerciseAnswerButton.clicked.connect(self.answerButton)
        self.ui.exerciseFinishButton.clicked.connect(self.exerciseFinished)

        self.ui.exerciseAnswerLineEdit.returnPressed.connect(self.answerButton)
        self.ui.nounForeignWord.returnPressed.connect(lambda : self.ui.nounTranslatedWord.setFocus())
        self.ui.nounTranslatedWord.returnPressed.connect(lambda : self.ui.nounDescription.setFocus())
        self.ui.verbForeignWord.returnPressed.connect(lambda : self.ui.verbTranslatedWord.setFocus())
        self.ui.verbTranslatedWord.returnPressed.connect(lambda : self.ui.nounDescription.setFocus())
        self.ui.adjectiveForeignWord.returnPressed.connect(lambda : self.ui.adjectiveTranslatedWord.setFocus())
        self.ui.adjectiveTranslatedWord.returnPressed.connect(lambda : self.ui.adjectiveDescription.setFocus())
        self.ui.adverbForeignWord.returnPressed.connect(lambda : self.ui.adverbTranslatedWord.setFocus())
        self.ui.adverbTranslatedWord.returnPressed.connect(lambda : self.ui.adverbDescription.setFocus())
        self.ui.otherForeignWord.returnPressed.connect(lambda : self.ui.otherTranslatedWord.setFocus())
        self.ui.otherTranslatedWord.returnPressed.connect(lambda : self.ui.otherDescription.setFocus())

        self.ui.downButton.clicked.connect(self.downButton)
        self.ui.upButton.clicked.connect(self.upButton)


        try:
            self.ldf = pd.read_csv("languages.csv",encoding="utf-8-sig",sep=";")
            self.ui.languageList.addItems(self.ldf["Language"])
            self.ui.exerciseLanguageList.addItems(self.ldf["Language"])
        except:
            self.ldf = pd.DataFrame({"Id":[],"Language":[]})

        try:
            self.gdf = pd.read_csv("groups.csv",encoding="utf-8-sig",sep=";")
            self.ui.groupList.addItems(self.gdf["Group"])
            self.ui.exerciseGroupList.addItems(self.gdf["Group"])
        except:
            self.gdf = pd.DataFrame({"Id":[],"Group":[]})

        try:
            self.wdf = pd.read_csv("words.csv",encoding="utf-8-sig",sep=";")
        except:
            self.wdf = pd.DataFrame({"Id":[],"Language":[],"Type":[],"Foreign word":[],"Translated word":[],"Description":[],"Chosen word":[],"Group":[]})

        if len(self.wdf) < 5:
            self.wordFrameListIndexs = [0,len(self.wdf)]
        else:
            self.wordFrameListIndexs = [0,5]

        self.addContexts()
        self.addModes()

        self.clearWordList()
        self.resetWordList(self.wordFrameListIndexs[0],self.wordFrameListIndexs[1])

    def setWordLayout(self,idW):
        return WordLayout(self.wdf.iloc[idW]["Foreign word"],self.wdf.iloc[idW]["Language"],self.wdf.iloc[idW]["Type"],self.wdf.iloc[idW]["Chosen word"],self.wdf.iloc[idW]["Translated word"],self.wdf.iloc[idW]["Description"],self.wordDeleted,self.wdf.iloc[idW]["Id"])

    def clearWordList(self):
        for i in range(self.wordFrameListIndexs[1]-self.wordFrameListIndexs[0]):
            old_layout = self.wordFrameList[i].layout()
            if old_layout != None:
                while old_layout.count():
                    item = old_layout.takeAt(0)
                    widget = item.widget()
                    if widget != None:
                        widget.setParent(None)
                QWidget().setLayout(old_layout)
    

    def resetWordList(self,idS,idF):
        wordIndex = []
        for i in range(idS,idF):
            wordIndex.append(i)
        for i in range(len(wordIndex)):
            self.wordFrameList[i].setLayout(self.setWordLayout(wordIndex[i]))

    def downButton(self):
        if self.wordFrameListIndexs[0] + 5 >= len(self.wdf):
            return
        elif self.wordFrameListIndexs[1] +5 > len(self.wdf):
            self.clearWordList()
            self.wordFrameListIndexs[0]+=5
            self.wordFrameListIndexs[1] = len(self.wdf)
        else:
            self.clearWordList()
            self.wordFrameListIndexs[0]+=5
            self.wordFrameListIndexs[1]+=5

        self.resetWordList(self.wordFrameListIndexs[0],self.wordFrameListIndexs[1])

    def upButton(self):
        if self.wordFrameListIndexs[0] == 0:
            return
        else:
            self.clearWordList()
            self.wordFrameListIndexs[1] = self.wordFrameListIndexs[0]
            self.wordFrameListIndexs[0]-= 5

        self.resetWordList(self.wordFrameListIndexs[0],self.wordFrameListIndexs[1])

    def newLanguageButton(self):
        if self.ui.newLanguageText.text() != "":
            language = self.ui.newLanguageText.text()
            for lan in self.ldf["Language"]:
                if lan == language:
                    self.preAddedLanguage()
                    self.ui.newLanguageText.setText("")
                    return

            self.ui.languageList.addItem(language)
            self.ui.exerciseLanguageList.addItem(language)
            self.ui.newLanguageText.setText("")
            self.lWriteToCsv(lan=language)

    def newGroupButton(self):
        if self.ui.newGroupText.text() != "":
            group = self.ui.newGroupText.text()
            for grp in self.gdf["Group"]:
                if grp == group:
                    self.preAddedGroup()
                    self.ui.newLanguageText.setText("")
                    return
            
            self.ui.groupList.addItem(group)
            self.ui.exerciseGroupList.addItem(group)
            self.ui.newGroupText.setText("")
            self.gWriteToCsv(grp=group)

    def nounButton(self):
        if self.ui.languageList.currentIndex() != 0:
            if self.ui.nounForeignWord.text() != "" and self.ui.nounTranslatedWord.text() != "":
                language = self.ui.languageList.currentText()
                foreignWord = self.ui.nounForeignWord.text()
                translatedWord = self.ui.nounTranslatedWord.text()
                description = self.ui.nounDescription.toPlainText()
                group = self.ui.groupList.currentText()
                chosen = self.ui.nounChosenCheck.isChecked()
                if description == "": description = "unfilled"

                self.ui.nounForeignWord.setText("")
                self.ui.nounTranslatedWord.setText("")
                self.ui.nounDescription.setText("")
                self.ui.nounChosenCheck.setChecked(False)

                if self.checkSameWord(fWord=foreignWord,tWord=translatedWord):
                    return
                self.wWriteToCsv(lan=language,typ="Noun",fw=foreignWord,tw=translatedWord,des=description,cw=chosen,grp=group)
                self.isNeedWordReset(len(self.wdf)-1)
            else: 
                self.incomplateFilling()
        else:   
            self.unselectedLanguage()

    def verbButton(self):
        if self.ui.languageList.currentIndex() != 0:
            if self.ui.verbForeignWord.text() != "" and self.ui.verbTranslatedWord.text() != "":
                language = self.ui.languageList.currentText()
                foreignWord = self.ui.verbForeignWord.text()
                translatedWord = self.ui.verbTranslatedWord.text()
                description = self.ui.verbDescription.toPlainText()
                group = self.ui.groupList.currentText()
                chosen = self.ui.verbChosenCheck.isChecked()
                if description == "": description = "unfilled"

                self.ui.verbForeignWord.setText("")
                self.ui.verbTranslatedWord.setText("")
                self.ui.verbDescription.setText("")
                self.ui.verbChosenCheck.setChecked(False)

                if self.checkSameWord(fWord=foreignWord,tWord=translatedWord):
                    return
                self.wWriteToCsv(lan=language,typ="Verb",fw=foreignWord,tw=translatedWord,des=description,cw=chosen,grp=group)
                self.isNeedWordReset(len(self.wdf)-1)
            else: 
                self.incomplateFilling()
        else:   
            self.unselectedLanguage()
        
    def adjectiveButton(self):
        if self.ui.languageList.currentIndex() != 0:
            if self.ui.adjectiveForeignWord.text() != "" and self.ui.adjectiveTranslatedWord.text() != "":
                language = self.ui.languageList.currentText()
                foreignWord = self.ui.adjectiveForeignWord.text()
                translatedWord = self.ui.adjectiveTranslatedWord.text()
                description = self.ui.adjectiveDescription.toPlainText()
                group = self.ui.groupList.currentText()
                chosen = self.ui.adjectiveChosenCheck.isChecked()
                if description == "": description = "unfilled"

                self.ui.adjectiveForeignWord.setText("")
                self.ui.adjectiveTranslatedWord.setText("")
                self.ui.adjectiveDescription.setText("")
                self.ui.adjectiveChosenCheck.setChecked(False)

                
                if self.checkSameWord(fWord=foreignWord,tWord=translatedWord):
                    return
                self.wWriteToCsv(lan=language,typ="Adjective",fw=foreignWord,tw=translatedWord,des=description,cw=chosen,grp=group)
                self.isNeedWordReset(len(self.wdf)-1)
            else: 
                self.incomplateFilling()
        else:   
            self.unselectedLanguage()

    def adverbButton(self):
        if self.ui.languageList.currentIndex() != 0:
            if self.ui.adverbForeignWord.text() != "" and self.ui.adverbTranslatedWord.text() != "":
                language = self.ui.languageList.currentText()
                foreignWord = self.ui.adverbForeignWord.text()
                translatedWord = self.ui.adverbTranslatedWord.text()
                description = self.ui.adverbDescription.toPlainText()
                group = self.ui.groupList.currentText()
                chosen = self.ui.adverbChosenCheck.isChecked()
                if description == "": description = "unfilled"

                self.ui.adverbForeignWord.setText("")
                self.ui.adverbTranslatedWord.setText("")
                self.ui.adverbDescription.setText("")
                self.ui.adverbChosenCheck.setChecked(False)

                
                if self.checkSameWord(fWord=foreignWord,tWord=translatedWord):
                    return
                self.wWriteToCsv(lan=language,typ="Adverb",fw=foreignWord,tw=translatedWord,des=description,cw=chosen,grp=group)
                self.isNeedWordReset(len(self.wdf)-1)
            else: 
                self.incomplateFilling()
        else:   
            self.unselectedLanguage()

    def otherButton(self):
        if self.ui.languageList.currentIndex() != 0:
            if self.ui.otherForeignWord.text() != "" and self.ui.otherTranslatedWord.text() != "":
                language = self.ui.languageList.currentText()
                foreignWord = self.ui.otherForeignWord.text()
                translatedWord = self.ui.otherTranslatedWord.text()
                description = self.ui.otherDescription.toPlainText()
                group = self.ui.groupList.currentText()
                chosen = self.ui.otherChosenCheck.isChecked()
                if description == "": description = "unfilled"

                self.ui.otherForeignWord.setText("")
                self.ui.otherTranslatedWord.setText("")
                self.ui.otherDescription.setText("")
                self.ui.otherChosenCheck.setChecked(False)

                if self.checkSameWord(fWord=foreignWord,tWord=translatedWord):
                    return
                self.wWriteToCsv(lan=language,typ="Other",fw=foreignWord,tw=translatedWord,des=description,cw=chosen,grp=group)
                self.isNeedWordReset(len(self.wdf)-1)
            else: 
                self.incomplateFilling()
        else:   
            self.unselectedLanguage()

    def checkSameWord(self,fWord,tWord):
        for ind,row in self.wdf[["Foreign word","Translated word"]].iterrows():
            f = row["Foreign word"]
            t = row["Translated word"]
            if fWord == f and tWord == t:
                self.sameWord()
                return True
        return False
    
    def isNeedWordReset(self,newWordID):
        print(newWordID,self.wordFrameListIndexs[1],len(self.wdf))
        if newWordID <= self.wordFrameListIndexs[1]:
            if self.wordFrameListIndexs[1] == len(self.wdf)-1:
                self.clearWordList()
                self.resetWordList(self.wordFrameListIndexs[0],len(self.wdf))

    def wWriteToCsv(self,lan,typ,fw,tw,des,cw,grp):
        self.wdf.loc[len(self.wdf)] = pd.Series({"Id":len(self.wdf),"Language":lan,"Type":typ,"Foreign word":fw,"Translated word":tw,"Description":des,"Chosen word":cw,"Group":grp})
        self.wdf.to_csv("words.csv",encoding="utf-8-sig",index=False,sep=";")

    def lWriteToCsv(self,lan):
        self.ldf.loc[len(self.ldf)] = pd.Series({"Id":len(self.ldf),"Language":lan})
        self.ldf.to_csv("languages.csv",encoding="utf-8-sig",index=False,sep=";")

    def gWriteToCsv(self,grp):
        self.gdf.loc[len(self.gdf)] = pd.Series({"Id":len(self.gdf),"Group":grp})
        self.gdf.to_csv("groups.csv",encoding="utf-8-sig",index=False,sep=";")

    def incomplateFilling(self):
        msg = QMessageBox()
        msg.setWindowTitle("Incompated Filling")
        msg.setText("You have to fill foreign word and translated word!")
        msg.setIcon(QMessageBox.Icon.Warning)
        x = msg.exec_()

    def unselectedLanguage(self):
        msg = QMessageBox()
        msg.setWindowTitle("Unselected Language")
        msg.setText("You have to choose a language above!")
        msg.setIcon(QMessageBox.Icon.Warning)
        x = msg.exec_()

    def preAddedLanguage(self):
        msg = QMessageBox()
        msg.setWindowTitle("Pre Added Language")
        msg.setText("You have already added this language!")
        msg.setIcon(QMessageBox.Icon.Warning)
        x = msg.exec_()

    def preAddedGroup(self):
        msg = QMessageBox()
        msg.setWindowTitle("Pre Added Group")
        msg.setText("You have already added this group!")
        msg.setIcon(QMessageBox.Icon.Warning)
        x = msg.exec_()

    def unselectedSettings(self):
        msg = QMessageBox()
        msg.setWindowTitle("Unselected Settings")
        msg.setText("You have to set exercise above!")
        msg.setIcon(QMessageBox.Icon.Warning)
        x = msg.exec_()

    def sameWord(self):
        msg = QMessageBox()
        msg.setWindowTitle("Same Word")
        msg.setText("You have same foreign and translated word!")
        msg.setIcon(QMessageBox.Icon.Warning)
        x = msg.exec_()

    def emptyList(self):
        msg = QMessageBox()
        msg.setWindowTitle("Empty List")
        msg.setText("You do not have any word!")
        msg.setIcon(QMessageBox.Icon.Warning)
        x = msg.exec_()

    def addContexts(self):
        self.ui.exerciseContextList.addItems(["Noun","Verb","Adjective","Adverb","Other","All of the topics"])

    def addModes(self):
        self.ui.exerciseModeList.addItems(["Random","Hurry"])

    def startButton(self):
        if self.ui.exerciseLanguageList.currentText() == "Select a language" or self.ui.exerciseModeList.currentText() == "Select a mode" or self.ui.exerciseContextList.currentText() == "Select a context":
            self.unselectedSettings()
            return
        self.ui.exerciseSettingsFrame.setEnabled(False)
        self.ui.exerciseFrame.setEnabled(True)
        match self.ui.exerciseModeList.currentText():
            case "Random":
                self.modeRandom()
            case "Hurry":
                self.modeHurry()

    def modeRandom(self):
        try:
            if self.ui.exerciseContextList.currentText() != "All of the topics":
                self.exWordList = self.wdf.copy().groupby("Language").get_group(self.ui.exerciseLanguageList.currentText()).groupby("Type").get_group(self.ui.exerciseContextList.currentText())
            else:
                self.exWordList = self.wdf.copy().groupby("Language").get_group(self.ui.exerciseLanguageList.currentText())
            self.modeRandomStep()
        except:
            self.emptyList()
            self.exerciseFinished()


    def modeRandomStep(self):
        if len(self.exWordList) == 0:
            self.exerciseFinished()
            return
        self.randIndex = random.randint(0,len(self.exWordList)-1)
        self.ui.exerciseChosenWord.setText(self.exWordList.iloc[self.randIndex]["Foreign word"])
        if self.exWordList.iloc[self.randIndex]["Description"] == "":
            self.ui.exerciseWordsDescription.setText("Unfilled")
        else : self.ui.exerciseWordsDescription.setText(self.exWordList.iloc[self.randIndex]["Description"])

    def modeHurry(self):
        try:
            if self.ui.exerciseContextList.currentText() != "All of the topics":
                self.exWordList = self.wdf.copy().groupby("Language").get_group(self.ui.exerciseLanguageList.currentText()).groupby("Type").get_group(self.ui.exerciseContextList.currentText())
            else:
                self.exWordList = self.wdf.copy().groupby("Language").get_group(self.ui.exerciseLanguageList.currentText())
            self.ui.timeBar.setValue(100)
            self.exerciseTimer.start(400)
            self.modeHurryStep()
        except:
            self.emptyList()
            self.exerciseFinished()

    def exerciseTimerFonk(self):
        if self.ui.timeBar.value() != 0:
            self.ui.timeBar.setValue(self.ui.timeBar.value() -4)
        else:
            self.exerciseFinished()

    def modeHurryStep(self):
        self.modeRandomStep()

    def answerButton(self):
        if self.exWordList.iloc[self.randIndex]["Translated word"] == self.ui.exerciseAnswerLineEdit.text():
            self.trueCount+=1
            self.ui.exerciseTrueScore.setText(str(self.trueCount))
            self.ui.exerciseTrueScore.setAlignment(Qt.AlignmentFlag.AlignCenter)
        elif self.ui.exerciseAnswerLineEdit.text() == "":
            self.passCount+=1
            self.ui.exercisePassScore.setText(str(self.passCount))
            self.ui.exercisePassScore.setAlignment(Qt.AlignmentFlag.AlignCenter)
        else:
            self.falseCount+=1
            self.ui.exerciseFalseScore.setText(str(self.falseCount))
            self.ui.exerciseFalseScore.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ui.exerciseAnswerLineEdit.setText("")
        self.exWordList.drop(self.exWordList.index[self.randIndex],inplace=True)
        self.exWordList.reset_index(drop=True,inplace=True)
        match self.ui.exerciseModeList.currentText():
            case "Random":
                self.modeRandomStep()
            case "Hurry":
                self.ui.timeBar.setValue(100)
                self.modeHurryStep()

    def exerciseFinished(self):
        self.exWordList = []
        self.randIndex = -1
        self.trueCount = 0
        self.ui.exerciseTrueScore.setText(str(self.trueCount))
        self.ui.exerciseTrueScore.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.falseCount = 0
        self.ui.exerciseFalseScore.setText(str(self.falseCount))
        self.ui.exerciseFalseScore.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.passCount = 0
        self.ui.exercisePassScore.setText(str(self.passCount))
        self.ui.exercisePassScore.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ui.exerciseChosenWord.setText("")
        self.ui.exerciseWordsDescription.setText("")
        self.ui.exerciseFrame.setEnabled(False)
        self.ui.exerciseSettingsFrame.setEnabled(True)
        if self.exerciseTimer.isActive(): self.exerciseTimer.stop()
        self.ui.timeBar.setValue(0)

    def wordDeleted(self,wordLayout: 'WordLayout'):
        print(wordLayout.wID)
        self.wdf.drop(self.wdf.index[(self.wdf["Id"] == wordLayout.wID)],inplace=True)
        self.wdf.reset_index(drop=True,inplace=True)
        self.wdf.to_csv("words.csv",encoding="utf-8-sig",index=False,sep=";")
        QWidget().setLayout(wordLayout)

        if self.wordFrameListIndexs[0] == len(self.wdf):
            self.upButton()
        else:
            self.clearWordList()
            self.resetWordList(self.wordFrameListIndexs[0],len(self.wdf))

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
    def __init__(self,word,language,wType,chosen,tWord,dWord,deletefunc,wID):
        QHBoxLayout.__init__(self)

        self.wordLabel = QLabel(word)
        self.wordLabel.setMinimumWidth(100)
        self.wordLabel.setMaximumWidth(100)

        self.languageLabel = QLabel(language)
        self.languageLabel.setMinimumWidth(100)
        self.languageLabel.setMaximumWidth(100)

        self.typeLabel = QLabel(wType)
        self.typeLabel.setMinimumWidth(100)
        self.typeLabel.setMaximumWidth(100)

        self.tWordLabel = QLabel(tWord)
        self.tWordLabel.setMinimumWidth(100)
        self.tWordLabel.setMaximumWidth(100)

        self.dWordLabel = QLabel(dWord)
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
        checked = False
        if state == Qt.CheckState.Checked:
            checked = True
        elif state == Qt.CheckState.Unchecked:
            checked = False
        df = pd.read_csv("words.csv",encoding="utf-8-sig",sep=";")
        df.loc[(df["Foreign word"] == self.wordLabel.text()) &(df["Translated word"] == self.tWordLabel.text()) &(df["Description"] == self.dWordLabel.text()),"Chosen word"] = checked
        df.to_csv("words.csv",encoding="utf-8-sig",index=False,sep=";")


app = QApplication(sys.argv)
win = mainWindow()
win.show()
sys.exit(app.exec_())

