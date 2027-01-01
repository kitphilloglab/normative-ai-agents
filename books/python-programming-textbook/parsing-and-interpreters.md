---
title: "字句解析・構文解析・論理式の評価"
---

## 学習目標

文字列から構造を抽出する処理を理解し、小さな論理式処理系を実装します。

## 処理系の段階

プログラミング言語や論理式は、単なる文字列ではなく構造をもつ表現です。字句解析（lexing）は文字列をトークンに分割し、構文解析（parsing）は文法に従って構造を組み立てます。意味解析では変数名や型などを検査し、評価器・インタプリタはその構造に意味を与えて実行します。実際の処理系でこれらの段階が完全に分離されるとは限りません。

ここでは命題変数、否定 `!`、連言 `&`、選言 `|`、括弧をもつ小さな言語を設計します。否定、連言、選言の順に結合が強くなるようにします。

```text
expr   ::= term ("|" term)*
term   ::= unary ("&" unary)*
unary  ::= "!" unary | "(" expr ")" | NAME
NAME   ::= ASCII英字に続くASCII英数字または下線の列
```

`*` は0回以上の反復です。構文木はタプルで表現し、解析の後で真理値割当てに従って評価します。

## 実装：命題論理の式を解析・評価する

```python
import re

TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_]*|[!&|()]|\s+")


def tokenize(source):
    tokens, pos = [], 0
    while pos < len(source):
        match = TOKEN.match(source, pos)
        if match is None:
            raise SyntaxError(f"不明な文字: 位置{pos}")
        word = match.group()
        if not word.isspace():
            tokens.append(word)
        pos = match.end()
    return tokens


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def accept(self, token):
        if self.peek() == token:
            self.pos += 1
            return True
        return False

    def parse(self):
        tree = self.expr()
        if self.peek() is not None:
            raise SyntaxError("余分なトークン")
        return tree

    def expr(self):
        tree = self.term()
        while self.accept("|"):
            tree = ("or", tree, self.term())
        return tree

    def term(self):
        tree = self.unary()
        while self.accept("&"):
            tree = ("and", tree, self.unary())
        return tree

    def unary(self):
        if self.accept("!"):
            return ("not", self.unary())
        if self.accept("("):
            tree = self.expr()
            if not self.accept(")"):
                raise SyntaxError("閉じ括弧が必要")
            return tree
        token = self.peek()
        if token is None or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", token):
            raise SyntaxError("命題変数が必要")
        self.pos += 1
        return ("var", token)


def variables(tree):
    if tree[0] == "var":
        return {tree[1]}
    return set().union(*(variables(child) for child in tree[1:]))


def evaluate(tree, valuation):
    for name in variables(tree):
        if name not in valuation or type(valuation[name]) is not bool:
            raise ValueError(f"真理値割当てが必要: {name}")

    def visit(node):
        op = node[0]
        if op == "var":
            return valuation[node[1]]
        if op == "not":
            return not visit(node[1])
        if op == "and":
            return visit(node[1]) and visit(node[2])
        if op == "or":
            return visit(node[1]) or visit(node[2])
        raise ValueError("未知の演算子")

    return visit(tree)


if __name__ == "__main__":
    tree = Parser(tokenize("p | q & !r")).parse()
    assert tree == ("or", ("var", "p"),
                    ("and", ("var", "q"), ("not", ("var", "r"))))
    assert evaluate(tree, {"p": False, "q": True, "r": False}) is True
    for source in ("p @ q", "p q", "(p", "p &", ""):
        try:
            Parser(tokenize(source)).parse()
        except SyntaxError:
            pass
        else:
            raise AssertionError(source)
    try:
        evaluate(tree, {"p": True})
    except ValueError:
        pass
    else:
        raise AssertionError("不完全な割当て")
    print(tree)
```

## 処理の仕組み

`tokenize` は現在位置から正規表現を照合し、認識できない文字を拒否します。単に全一致を列挙するだけでは、途中の不正文字を見落とす実装になることがあります。`Parser` の各メソッドは文法の非終端記号に対応し、必要に応じて他のメソッドを再帰的に呼びます。この方法を再帰下降構文解析といいます。

`p | q & !r` は `p | (q & (!r))` として解釈されます。評価の前にすべての命題変数への真理値割当てを検査します。これにより、短絡評価で未割当ての変数が偶然無視されることを防ぎます。文字列をPythonのコードとして実行する `eval` は不要です。

## 演習と解答の方針

1. `!(p | q)` を `p=False, q=True` で評価する。解答：False。
2. `p & q | r` の構文木を示す。解答：`("or", ("and", ("var", "p"), ("var", "q")), ("var", "r"))`。
3. 含意を追加する。解答方針：選言より弱い結合順位の非終端記号を追加し、右結合なら再帰で右辺を解析する。意味は `not p or q`。

## 発展

この実装は再帰深度、入力サイズ、エラーメッセージの位置情報などに制限があり、不特定多数向けサービスにそのまま使うものではありません。論理式の充足可能性判定、様相論理のモデル検査、証明探索は別章で扱う予定です。

## まとめ

構文と意味を分離することで、独自の言語や論理体系をプログラムで操作できます。

## 参考文献

- Shaw, Z. A. (2018). *Learn More Python 3 the Hard Way: The Next Step for New Python Programmers*. Addison-Wesley, Exercises 31–37（本章の命題論理処理系は独自の教材）（S0003）。本章の説明・例題は独自に構成。
