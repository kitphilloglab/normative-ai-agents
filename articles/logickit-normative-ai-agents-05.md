---
title: "pytestとGitHub ActionsによるAI研究開発の品質管理"
emoji: "🧪"
type: "tech"
topics: ["python","pytest","githubactions","testing","ci"]
published: true
---

# はじめに

LogicKitの第5回です。これまでに、OWPの有限モデル、型付きの評価インターフェース、PydanticによるJSON入力検証を実装しました。今回は、これらが変更後も期待どおりに動くかを自動的に確認する仕組みを構築します。

ソースコード：[quality_tests/test_boundary.py](https://github.com/kitphilloglab/normative-ai-agents/blob/main/quality_tests/test_boundary.py)

# 1. 論理学とソフトウェアの検証

数理論理学では、推論規則の妥当性、体系の健全性、完全性などを数学的に検討します。ソフトウェアのテストはこれとは異なり、プログラムが定められた入力に対して期待する動作をするかを確認します。

例えば、ある論理体系で一般に成立することが証明された性質について、実装がその性質を満たすかを具体的なモデルで確認できます。逆にテストが通ったからといって、任意のモデルについて健全性が証明されたことにはなりません。

形式的研究と計算機実装を接続するには、両者の検証範囲を区別することが重要です。

# 2. テスト対象を整理する

| 対象 | 検証すること |
| --- | --- |
| FiniteModel | 許可・義務の意味条件、未知の結果の拒否 |
| Candidate | 候補の初期化と空白名の拒否 |
| OWPEvaluator | 意味論の正しい呼び出し |
| CandidateInput | JSONの形式・型・必須条件 |
| evaluate_json | 入力検証から評価結果までの連携 |

Day 01では標準ライブラリのunittestを用いて8件のテストを用意しました。今回は既存のテストを残し、pytestで境界の追加テストを実行します。pytestはunittest形式のテストも収集できます。

# 3. テストの実行環境

Day 02の設定を使い、次のコマンドで開発依存関係を導入します。

```bash
uv sync
uv run python -m pytest -q
```

pyproject.tomlでは、既存のtestsディレクトリと新設したquality_testsディレクトリをテスト対象として指定しています。

# 4. fixtureによるモデルの共有

複数のテストで同じ有限モデルを利用するため、fixtureを定義します。

```python
import pytest
from normative_ai.agent import OWPEvaluator
from normative_ai.core import FiniteModel

@pytest.fixture
def evaluator():
    return OWPEvaluator(
        FiniteModel(
            frozenset({"a", "b", "c"}),
            frozenset({"a", "b"}),
        )
    )
```

テスト関数の引数にevaluatorを記述すると、pytestがfixtureの結果を提供します。モデルの準備を各テストに繰り返し記述する必要がありません。ここではデフォルトの関数スコープを利用しているため、テスト間で状態が意図せず共有される危険も抑えられます。

# 5. パラメータ化による意味条件の検証

同じ判定処理について複数の入力を検証する場合、pytest.mark.parametrizeが便利です。

```python
from normative_ai.agent import Candidate

@pytest.mark.parametrize(
    ("outcomes", "permitted", "obligatory"),
    [
        ({"a"}, True, False),
        ({"a", "b"}, True, True),
        ({"c"}, False, False),
        ({"a", "b", "c"}, False, False),
    ],
)
def test_assessment(evaluator, outcomes, permitted, obligatory):
    result = evaluator.assess(
        Candidate("proposal", frozenset(outcomes))
    )
    assert (result.permitted, result.obligatory) == (
        permitted, obligatory
    )
```

4種類の入力がそれぞれ独立したテストケースとして実行されます。特に、強い許可と義務を区別できているか、理想集合を拡大したとき義務が失われるかを確認します。

テストの期待値は実装の実行結果をそのまま写すのではなく、有限モデルの意味条件から導出することが重要です。

# 6. 異常系のテスト

入力が正しい場合だけでなく、不正なデータを拒否することも検証します。

```python
from pydantic import ValidationError
from normative_ai.schemas import CandidateInput

@pytest.mark.parametrize("raw", [
    '{"name":" ","outcomes":["a"]}',
    '{"name":"x","outcomes":[]}',
    '{"name":"x","outcomes":[1]}',
    '{"name":"x","outcomes":["a"],"permitted":true}',
    '{"name":"x","outcomes":[" "]}',
    'not json',
])
def test_invalid_json(raw):
    with pytest.raises(ValidationError):
        CandidateInput.model_validate_json(raw)
```

pytest.raisesは指定した例外が発生することを確認します。例えば、外部入力にpermittedという未定義属性が付けられた場合に拒否されることを検証しています。

さらに、スキーマ上は正しいものの、モデルに存在しない結果もテストします。

```python
from normative_ai.schemas import evaluate_json

def test_unknown_outcome(evaluator):
    with pytest.raises(ValueError):
        evaluate_json(
            '{"name":"x","outcomes":["unknown"]}',
            evaluator,
        )
```

このケースではJSON形式も文字列の型も正しいため、Pydanticの検証だけでは拒否されません。有限モデルにおける妥当性の検査が別途必要であることが分かります。

# 7. 回帰テストと統合テスト

回帰テストとは、既に動作していた機能が変更によって壊れていないかを確認するテストです。

例えば、将来LLMの出力を受け付けるために入力スキーマを変更した場合でも、ロスの推論に対する有限モデル上の反例や、不正な理想集合の拒否などが保持されなければなりません。

統合テストでは、入力の検証、内部モデルへの変換、規範評価、結果の出力という一連の処理を検証します。今回のevaluate_jsonの正常系テストが、その小規模な例に当たります。

# 8. 実行結果

執筆・検証環境に導入済みのPython 3.13.5、pytest 9.0.2、Pydantic 2.13.5で実行しました。

```bash
python -m pytest -q tests quality_tests
```

確認できた結果は、Day 01の8件と今回追加した14件を合わせて22件成功（pytestによる3件のsubtestも成功）です。

追加テストの内訳は次のとおりです。

| テスト内容 | 件数 |
| --- | ---: |
| 有限モデルの候補評価 | 4 |
| 不正なJSON入力 | 6 |
| JSONから評価結果への変換 | 1 |
| 未知の結果の拒否 | 1 |
| 複数候補の一括評価 | 1 |
| 空白名の拒否 | 1 |
| 合計 | 14 |

これは限られたテストケースの実行結果であって、プログラム全体の安全性や理論体系の健全性・完全性を証明するものではありません。

# 9. GitHub ActionsによるCI

手元でテストを実行するだけでは、変更のたびに検証されることは保証されません。継続的インテグレーション（CI）では、コミットやプルリクエストを契機として検査を自動実行します。

今回、既存のDay 01用ワークフローを残したまま、次のファイルを追加します。

```yaml
name: Agent quality checks
on: [push, pull_request]
permissions:
  contents: read
jobs:
  quality:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ['3.11', '3.12', '3.13']
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
      - run: python -m pip install uv
      - run: uv sync --python ${{ matrix.python-version }}
      - run: uv run ruff check normative_ai tests quality_tests examples
      - run: uv run python -m pytest -q
      - run: uv run python -m examples.demo
```

matrixを使用すると、複数のPythonバージョンで同じ検証手順を実行できます。これにより、特定の実行環境に依存する問題を発見しやすくなります。

ただし、現段階では依存ライブラリとActionsの参照先を完全なハッシュで固定していません。検証済みのuv.lockを追加し、uv sync --lockedを使用することや、サプライチェーン対策を講じることは今後の改善課題です。

CI設定の登録とCI成功は別です。GitHub Actions上での実行結果は[Actionsタブ](https://github.com/kitphilloglab/normative-ai-agents/actions)で確認できます。この記事の執筆時点では、ホスト上での成功およびRuffの実行結果は未確認です。

# 10. 次の評価段階

今後LLMを統合する場合、決定的な意味論のテストに加え、確率的なモデル出力の評価が必要になります。モデル名、設定、入力データ、実行回数などを記録し、規範遵守率、タスク達成率、過剰拒否率、処理時間を比較する予定です。

単にテストの件数を増やすだけではなく、どの失敗を検出するためのテストなのかを明確にし、検証範囲を説明できるようにします。

# おわりに

Day 01からDay 05までで、有限モデル、型付き評価器、入力検証、テスト、CI設定という基盤を構築しました。次の段階では機械学習と深層学習の数理的基礎をPythonで実装し、LLMベースの研究開発へ進みます。

本記事とテストコードはChatGPTの開発支援を利用して作成しています。確認済みのローカル結果と未確認のCI結果を区別して記載しました。

# 参考資料

- [pytest Documentation](https://docs.pytest.org/en/stable/)
- [pytest: Parametrizing tests](https://docs.pytest.org/en/stable/how-to/parametrize.html)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
