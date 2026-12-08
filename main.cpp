#include <QCoreApplication>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QFile>
#include <QTextStream>
#include <iostream>
#include <string>

struct Transition {
    QString from;
    QString symbol; // пустая строка = ε
    QString to;
};

struct ENFA {
    QString kind = "enfa";
    QStringList alphabet;
    QStringList states;
    QString start;
    QStringList finals;
    QList<Transition> transitions;
};

// Фрагмент автомата: вход и выход
struct Fragment {
    QString entry;
    QString exit;
};

// Глобальный счётчик состояний
static int stateCounter = 0;

static QString newState() {
    return "q" + QString::number(stateCounter++);
}

// Собираем ε-НКА из списка фрагментов
static ENFA buildENFA(const QStringList &alphabet,
                      const QList<Fragment> &fragments,
                      const QList<Transition> &transitions) {
    ENFA enfa;
    enfa.alphabet = alphabet;
    for (const Fragment &f : fragments) {
        enfa.states.append(f.entry);
        enfa.states.append(f.exit);
    }
    enfa.states.removeDuplicates();
    enfa.start = fragments.first().entry;
    enfa.finals.append(fragments.last().exit);
    enfa.transitions = transitions;
    return enfa;
}

// Рекурсивное построение фрагмента по AST
static Fragment buildFragment(const QJsonObject &ast,
                              QList<Transition> &transitions,
                              QStringList &alphabet) {
    QString op = ast["op"].toString();

    if (op == "literal") {
        QString value = ast["value"].toString();
        if (!alphabet.contains(value)) alphabet.append(value);
        QString entry = newState();
        QString exit = newState();
        transitions.append({entry, value, exit});
        return {entry, exit};
    }

    if (op == "epsilon") {
        QString entry = newState();
        QString exit = newState();
        transitions.append({entry, "", exit}); // ε-переход
        return {entry, exit};
    }

    if (op == "empty") {
        QString entry = newState();
        QString exit = newState();
        // дуги нет — язык пустой
        return {entry, exit};
    }

    if (op == "union") {
        Fragment left = buildFragment(ast["left"].toObject(), transitions, alphabet);
        Fragment right = buildFragment(ast["right"].toObject(), transitions, alphabet);
        QString entry = newState();
        QString exit = newState();
        transitions.append({entry, "", left.entry});
        transitions.append({entry, "", right.entry});
        transitions.append({left.exit, "", exit});
        transitions.append({right.exit, "", exit});
        return {entry, exit};
    }

    if (op == "concat") {
        Fragment left = buildFragment(ast["left"].toObject(), transitions, alphabet);
        Fragment right = buildFragment(ast["right"].toObject(), transitions, alphabet);
        transitions.append({left.exit, "", right.entry});
        return {left.entry, right.exit};
    }

    if (op == "star") {
        Fragment body = buildFragment(ast["expr"].toObject(), transitions, alphabet);
        QString entry = newState();
        QString exit = newState();
        transitions.append({entry, "", body.entry});   // вход в тело
        transitions.append({body.exit, "", exit});     // выход из тела
        transitions.append({body.exit, "", body.entry}); // повтор
        transitions.append({entry, "", exit});         // пропуск (ε)
        return {entry, exit};
    }

    std::cerr << "Unknown op: " << op.toStdString() << std::endl;
    return {"", ""};
}

static QJsonObject enfaToJson(const ENFA &enfa) {
    QJsonObject obj;
    obj["kind"] = enfa.kind;

    QJsonArray alphabet;
    for (const QString &s : enfa.alphabet) alphabet.append(s);
    obj["alphabet"] = alphabet;

    QJsonArray states;
    for (const QString &s : enfa.states) states.append(s);
    obj["states"] = states;

    obj["start"] = enfa.start;

    QJsonArray finals;
    for (const QString &s : enfa.finals) finals.append(s);
    obj["finals"] = finals;

    QJsonArray transitions;
    for (const Transition &t : enfa.transitions) {
        QJsonObject tr;
        tr["from"] = t.from;
        tr["symbol"] = t.symbol.isEmpty() ? QJsonValue::Null : QJsonValue(t.symbol);
        tr["to"] = t.to;
        transitions.append(tr);
    }
    obj["transitions"] = transitions;

    return obj;
}

int main(int argc, char *argv[]) {
    QCoreApplication app(argc, argv);

    QString input;

    if (argc > 1) {
        QFile file(argv[1]);
        if (!file.open(QIODevice::ReadOnly | QIODevice::Text)) {
            std::cerr << "Cannot open file: " << argv[1] << std::endl;
            return 1;
        }
        QTextStream in(&file);
        input = in.readAll();
        file.close();
    } else {
        QTextStream in(stdin);
        input = in.readAll();
    }

    QJsonParseError error;
    QJsonDocument doc = QJsonDocument::fromJson(input.toUtf8(), &error);
    if (error.error != QJsonParseError::NoError) {
        std::cerr << "JSON parse error: " << error.errorString().toStdString() << std::endl;
        return 1;
    }

    QJsonObject obj = doc.object();

    if (!obj.contains("version") || obj["version"].toInt() != 1) {
        std::cerr << "Unsupported version" << std::endl;
        return 1;
    }

    if (!obj.contains("ast")) {
        std::cerr << "Missing ast field" << std::endl;
        return 1;
    }

    QJsonObject ast = obj["ast"].toObject();

    // Собираем алфавит из входного JSON (контракт 6.1)
    QStringList alphabet;
    for (const QJsonValue &v : obj["alphabet"].toArray()) {
        alphabet.append(v.toString());
    }

    QList<Transition> transitions;
    QStringList astAlphabet;
    Fragment root = buildFragment(ast, transitions, astAlphabet);

    // Объединяем алфавиты: из входа + из AST
    for (const QString &s : astAlphabet) {
        if (!alphabet.contains(s)) alphabet.append(s);
    }
    alphabet.sort();

    ENFA enfa;
    enfa.kind = "enfa";
    enfa.alphabet = alphabet;
    enfa.states = QStringList{root.entry, root.exit};
    // Собираем все упомянутые состояния
    QSet<QString> allStates;
    allStates.insert(root.entry);
    allStates.insert(root.exit);
    for (const Transition &t : transitions) {
        allStates.insert(t.from);
        allStates.insert(t.to);
    }
    enfa.states = QStringList(allStates.begin(), allStates.end());
    enfa.states.sort();
    enfa.start = root.entry;
    enfa.finals = QStringList{root.exit};
    enfa.transitions = transitions;

    QJsonObject result;
    result["version"] = 1;
    result["enfa"] = enfaToJson(enfa);

    QJsonDocument outDoc(result);
    std::cout << outDoc.toJson(QJsonDocument::Compact).toStdString() << std::endl;

    return 0;
}