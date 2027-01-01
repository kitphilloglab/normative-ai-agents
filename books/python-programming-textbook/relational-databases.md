---
title: "関係データベースとSQLite"
---

## 学習目標

表、主キー、外部キー、SQL、トランザクションを理解し、Pythonからデータベースを操作します。

## データモデル

ファイルに情報を蓄積するだけでは、データの整合性を維持することが難しくなる場合があります。関係データベースでは情報を表として表し、行・列・制約によってデータを管理します。研究プロジェクトとその作業を管理する例では、プロジェクトのIDを主キーとし、作業が属するプロジェクトを外部キーで指定できます。

| 操作 | SQL |
|---|---|
| 登録 | INSERT |
| 取得 | SELECT |
| 更新 | UPDATE |
| 削除 | DELETE |

これらをCRUDと呼びます。テーブルの定義には `CREATE TABLE` を使用します。複数の操作を一つのまとまりとして確定または取り消す仕組みがトランザクションです。

## 実装：研究プロジェクトと作業管理

学習用としてメモリ上のSQLiteデータベースを使用します。実際にデータを保存するには `:memory:` の代わりにファイル名を指定します。

```python
import sqlite3
from contextlib import closing
from dataclasses import dataclass


@dataclass(frozen=True)
class Task:
    title: str
    project: str


def create_schema(db):
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("CREATE TABLE project (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
    db.execute("""CREATE TABLE task (
        id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES project(id),
        title TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0, 1))
    )""")


def unfinished(db):
    rows = db.execute("""SELECT task.title, project.name
        FROM task JOIN project ON task.project_id = project.id
        WHERE task.done = 0 ORDER BY task.id""")
    return [Task(title, project) for title, project in rows]


if __name__ == "__main__":
    with closing(sqlite3.connect(":memory:")) as db:
        create_schema(db)
        with db:
            project_id = db.execute("INSERT INTO project(name) VALUES (?)",
                                    ("論理式の評価",)).lastrowid
            task_id = db.execute("INSERT INTO task(project_id, title) VALUES (?, ?)",
                                 (project_id, "単体テスト")).lastrowid
        assert unfinished(db) == [Task("単体テスト", "論理式の評価")]
        with db:
            db.execute("UPDATE task SET done = 1 WHERE id = ?", (task_id,))
        assert unfinished(db) == []
        try:
            with db:
                db.execute("INSERT INTO task(project_id, title) VALUES (?, ?)",
                           (-1, "不正な参照"))
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("外部キー制約が働いていない")
        with db:
            db.execute("DELETE FROM task WHERE id = ?", (task_id,))
        assert db.execute("SELECT COUNT(*) FROM task").fetchone() == (0,)
```

## コードの読み方

`?` は値のプレースホルダーです。値はSQL文字列と分離して渡します。入力値を文字列連結でSQLへ埋め込むと、SQLインジェクションなどの問題が起きます。プレースホルダーはテーブル名や列名のような識別子の置換には使えないため、動的な識別子が必要な場合は別途許可リストなどで制限します。

`JOIN` は関連する表を条件に従って結合します。`CHECK` は値の制約です。SQLiteの外部キー検査はこの例のように接続ごとに明示的に有効化します。`with db:` は開いているトランザクションのコミットまたはロールバックに用い、接続そのものを閉じるわけではないため `closing` を組み合わせています。

## オブジェクトと表

`Task` は取得した行をPythonオブジェクトに対応させる簡単な例です。ORM（オブジェクト関係マッピング）は、オブジェクトと関係データの対応を体系化します。本例は読み取りの変換だけであり、本格的なORMではありません。実務では既存のORMを検討し、トランザクションや発行されるSQLを理解したうえで使用します。

## 演習と解答の方針

1. 完了済みの作業一覧を取得する。解答：`WHERE task.done = 1` に変更する。
2. `UPDATE` で `WHERE` を省略するとどうなるか。解答：条件を指定しないため全行が更新対象となる。
3. 同じプロジェクトで同じ作業名を重複登録できないようにする。解答：テーブル定義に `UNIQUE(project_id, title)` を加える。

## まとめ

データの関係と制約を明示し、値を安全に束縛してSQLを実行します。

## 参考文献

- Shaw, Z. A. (2018). *Learn More Python 3 the Hard Way: The Next Step for New Python Programmers*. Addison-Wesley, Exercises 38–45, pp. 160–187（S0003）。本章の説明・例題は独自に構成。
