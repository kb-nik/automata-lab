#include <QApplication>
#include <QWidget>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QLineEdit>
#include <QPushButton>
#include <QComboBox>
#include <QTableWidget>
#include <QHeaderView>
#include <QLabel>
#include <QGroupBox>
#include <QProcess>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QString>
#include <QStringList>
#include <QList>
#include <QDir>
#include <QFile>

// Переносимый поиск корня проекта:
// 1. Переменная окружения AUTOMATA_ROOT (приоритет).
// 2. Текущая рабочая директория (если запущен из корня проекта).
// Если run.py не найден — GUI покажет понятную ошибку.
static QString findProjectRoot() {
    const QString env = QString::fromLocal8Bit(qgetenv("AUTOMATA_ROOT"));
    if (!env.isEmpty() && QFile::exists(env + "/run.py")) {
        return env;
    }
    const QString cwd = QDir::currentPath();
    if (QFile::exists(cwd + "/run.py")) {
        return cwd;
    }
    return QString(); // пустая строка = не нашли
}

static const QString APP_STYLE = R"(
    QWidget {
        background-color: #2b2b2b;
        color: #e0e0e0;
        font-family: "Segoe UI", Arial, sans-serif;
        font-size: 13px;
    }
    QHeaderView::section {
        background-color: #4a9eff;
        color: white;
        padding: 6px;
        border: 1px solid #3a8eef;
        font-weight: bold;
    }
    QTableCornerButton::section {
        background-color: #3a8eef;
        color: white;
        border: 1px solid #2a7edf;
    }
    QLineEdit, QComboBox, QPlainTextEdit {
        background-color: #3c3c3c;
        border: 1px solid #555;
        border-radius: 4px;
        padding: 6px;
        color: #e0e0e0;
    }
    QLineEdit:focus, QComboBox:focus {
        border: 1px solid #4a9eff;
    }
    QPushButton {
        background-color: #4a9eff;
        color: white;
        border: none;
        border-radius: 4px;
        padding: 8px 16px;
        font-weight: bold;
    }
    QPushButton:hover { background-color: #5aaeff; }
    QPushButton:pressed { background-color: #3a8eef; }
    QTableWidget {
        background-color: #3c3c3c;
        alternate-background-color: #444;
        gridline-color: #555;
        border: 1px solid #555;
        border-radius: 4px;
    }
    QTableWidget::item { padding: 4px; }
    QGroupBox {
        border: 1px solid #555;
        border-radius: 4px;
        margin-top: 12px;
        padding-top: 16px;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 4px;
        color: #4a9eff;
        font-weight: bold;
    }
)";

struct Transition { QString from; QString symbol; QString to; };
struct Automaton {
    QString kind;
    QStringList alphabet;
    QStringList states;
    QString start;
    QStringList finals;
    QList<Transition> transitions;
};

static Automaton parseAutomaton(const QJsonObject &obj) {
    Automaton a;
    a.kind = obj["kind"].toString();
    a.start = obj["start"].toString();
    for (const QJsonValue &v : obj["alphabet"].toArray()) a.alphabet.append(v.toString());
    for (const QJsonValue &v : obj["states"].toArray()) a.states.append(v.toString());
    for (const QJsonValue &v : obj["finals"].toArray()) a.finals.append(v.toString());
    for (const QJsonValue &v : obj["transitions"].toArray()) {
        QJsonObject t = v.toObject();
        a.transitions.append({t["from"].toString(), t["symbol"].toString(), t["to"].toString()});
    }
    return a;
}

static const QString EPS = QChar(0x03B5);

int main(int argc, char *argv[]) {
    QApplication app(argc, argv);
    app.setStyleSheet(APP_STYLE);

    QWidget window;
    window.setWindowTitle("Automata Lab");
    window.resize(720, 560);

    auto *root = new QVBoxLayout(&window);
    root->setSpacing(12);
    root->setContentsMargins(16, 16, 16, 16);

    auto *title = new QLabel("Automata Lab — Построение ДКА");
    title->setStyleSheet("font-size: 18px; font-weight: bold; color: #4a9eff;");
    root->addWidget(title);

    auto *inputGroup = new QGroupBox("Регулярное выражение");
    auto *inputLayout = new QHBoxLayout(inputGroup);
    auto *regexInput = new QLineEdit;
    regexInput->setPlaceholderText("Например: (0+1)*0a(ba)*");
    regexInput->setText("(0+1)*0a(ba)*");
    auto *buildBtn = new QPushButton("Построить");
    buildBtn->setFixedWidth(120);
    inputLayout->addWidget(regexInput);
    inputLayout->addWidget(buildBtn);
    root->addWidget(inputGroup);

    auto *stageGroup = new QGroupBox("Стадия построения");
    auto *stageLayout = new QHBoxLayout(stageGroup);
    auto *stageCombo = new QComboBox;
    stageCombo->addItems({"ε-НКА (Томпсон)", "НКА (без ε)", "ДКА (подмножества)", "ДКА (Бжозовский)"});
    stageLayout->addWidget(stageCombo);
    root->addWidget(stageGroup);

    auto *tableGroup = new QGroupBox("Таблица переходов");
    auto *tableLayout = new QVBoxLayout(tableGroup);
    auto *table = new QTableWidget(0, 3);
    table->setHorizontalHeaderLabels({"Из состояния", "Символ", "В состояние"});
    table->horizontalHeader()->setSectionResizeMode(QHeaderView::Stretch);
    table->setAlternatingRowColors(true);
    table->setSelectionBehavior(QTableWidget::SelectRows);
    table->setEditTriggers(QTableWidget::NoEditTriggers);
    tableLayout->addWidget(table);
    root->addWidget(tableGroup);

    auto *infoLabel = new QLabel;
    infoLabel->setStyleSheet("font-size: 12px; color: #aaa;");
    root->addWidget(infoLabel);

    auto *equivGroup = new QGroupBox("Проверка эквивалентности");
    auto *equivLayout = new QVBoxLayout(equivGroup);
    auto *equivLabel = new QLabel("—");
    equivLabel->setStyleSheet("font-weight: bold; color: #aaa;");
    equivLayout->addWidget(equivLabel);
    root->addWidget(equivGroup);

    auto *errorLabel = new QLabel;
    errorLabel->setStyleSheet("color: #ff6b6b; font-weight: bold;");
    root->addWidget(errorLabel);

    // Хранилище результатов
    Automaton enfa, nfa, dfaSubset, dfaDerivative;
    bool hasResult = false;
    bool equivalent = false;
    QString counterexample;

    auto updateTable = [&](const Automaton &automaton) {
        table->setRowCount(automaton.transitions.size());
        int r = 0;
        for (const Transition &t : automaton.transitions) {
            QString sym = t.symbol.isEmpty() ? EPS : t.symbol;
            table->setItem(r, 0, new QTableWidgetItem(t.from));
            table->setItem(r, 1, new QTableWidgetItem(sym));
            table->setItem(r, 2, new QTableWidgetItem(t.to));
            ++r;
        }
        QString finals = automaton.finals.isEmpty() ? QString("—") : automaton.finals.join(", ");
        infoLabel->setText(QString("Начальное: <b>%1</b>   Финальные: <b>%2</b>   Состояний: <b>%3</b>   Переходов: <b>%4</b>")
                               .arg(automaton.start, finals)
                               .arg(automaton.states.size())
                               .arg(automaton.transitions.size()));
    };

    auto applyStage = [&]() {
        if (!hasResult) {
            errorLabel->setText("Сначала нажмите «Построить»");
            return;
        }
        errorLabel->setText("");
        int idx = stageCombo->currentIndex();
        if (idx == 0) updateTable(enfa);
        else if (idx == 1) updateTable(nfa);
        else if (idx == 2) updateTable(dfaSubset);
        else if (idx == 3) updateTable(dfaDerivative);

        if (idx >= 2) {
            if (equivalent) {
                equivLabel->setText("ДКА (подмножества) ≡ ДКА (Бжозовский): да");
                equivLabel->setStyleSheet("font-weight: bold; color: #6bff6b;");
            } else {
                QString text = "ДКА не эквивалентны. Контрпример: ";
                text += counterexample.isEmpty() ? "ε" : counterexample;
                equivLabel->setText(text);
                equivLabel->setStyleSheet("font-weight: bold; color: #ff6b6b;");
            }
        } else {
            equivLabel->setText("Эквивалентность проверяется только для двух ДКА");
            equivLabel->setStyleSheet("color: #aaa;");
        }
    };

    QObject::connect(buildBtn, &QPushButton::clicked, [&]() {
        QString regex = regexInput->text().trimmed();
        if (regex.isEmpty()) {
            errorLabel->setText("Введите регулярное выражение");
            return;
        }
        errorLabel->setText("Запуск run.py...");
        buildBtn->setEnabled(false);

        const QString root = findProjectRoot();
        if (root.isEmpty()) {
            errorLabel->setText(
                "Не найден run.py. Задайте переменную окружения AUTOMATA_ROOT "
                "или запустите GUI из корня проекта.");
            buildBtn->setEnabled(true);
            return;
        }

        QProcess process;
        process.setWorkingDirectory(root);
        process.start("py", {"-3", "run.py"});

        if (!process.waitForStarted(3000)) {
            errorLabel->setText("Не удалось запустить py. Проверьте путь к Python.");
            buildBtn->setEnabled(true);
            return;
        }

        QString inputJson = QString(R"({"version":1,"regex":")") + regex + R"("})";
        process.write(inputJson.toUtf8());
        process.closeWriteChannel();

        if (!process.waitForFinished(5000)) {
            process.kill();
            errorLabel->setText("Таймаут: run.py не завершился за 5 секунд");
            buildBtn->setEnabled(true);
            return;
        }

        QString stdOut = process.readAllStandardOutput();
        QString stdErr = process.readAllStandardError();

        if (process.exitCode() != 0) {
            errorLabel->setText("run.py завершился с ошибкой: " + stdErr);
            buildBtn->setEnabled(true);
            return;
        }

        QJsonParseError pe;
        QJsonDocument doc = QJsonDocument::fromJson(stdOut.toUtf8(), &pe);
        if (pe.error != QJsonParseError::NoError) {
            errorLabel->setText("Ошибка парсинга JSON: " + pe.errorString());
            buildBtn->setEnabled(true);
            return;
        }

        QJsonObject result = doc.object();
        enfa = parseAutomaton(result["enfa"].toObject());
        nfa = parseAutomaton(result["nfa"].toObject());
        dfaSubset = parseAutomaton(result["dfa_subset"].toObject());
        dfaDerivative = parseAutomaton(result["dfa_derivative"].toObject());
        equivalent = result["equivalent"].toBool();
        counterexample = result["counterexample"].toString();
        hasResult = true;

        errorLabel->setText("");
        buildBtn->setEnabled(true);
        applyStage();
    });

    QObject::connect(stageCombo, QOverload<int>::of(&QComboBox::currentIndexChanged), [&](int) {
        applyStage();
    });

    window.show();
    return app.exec();
}