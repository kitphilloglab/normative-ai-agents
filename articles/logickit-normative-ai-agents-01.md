---
title: "LogicKit始動：論理学からAIエージェントの研究開発へ"
emoji: "🧠"
type: "tech"
topics: ["python", "ai", "llm", "aiagent", "logic"]
published: true
---

# はじめに

はじめまして。北園純也（Junya Kitazono）です。専修大学大学院で哲学・論理学を研究しています。

これまで、義務論理、行為者論理、時相論理、認識論理などを中心に、規範的推論や合理的行為の形式的構造について研究してきました。近年は、こうした研究を機械倫理（Machine Ethics）へと展開しています。

このたび、LogicKitという名称で、論理学の理論的成果を人工知能やソフトウェアの研究開発に接続する活動を始めます。今後は、Pythonによる実装、LLMを利用したAIエージェント、形式的推論、マルチエージェントシステム、機械学習などを扱っていく予定です。

最初のプロジェクトは、**Normative AI Agents（規範的AIエージェントシステム）**です。本記事では、研究開発の背景と設計方針を示し、義務論理の小さな意味論的モデルをPythonで実装します。

ソースコード：[GitHub — normative-ai-agents](https://github.com/kitphilloglab/normative-ai-agents)

# 1. AIエージェントは何をすべきか

LLMを利用するAIエージェントは、自然言語で与えられた要求を解釈し、計画を立て、外部ツールを利用して処理を実行することができます。しかし、目的を達成できることと、その目的を達成するための行為が許容されることとは異なります。

例えば、顧客情報を含む資料を分析して報告書を作成するエージェントを考えます。社内での分析は許容される一方、個人情報を含む資料を無断で社外に送信することは、設定された情報管理規範に反するかもしれません。

さらに、送信がすでに行われたと判明した場合には、送信を控えることだけでは問題は解決しません。管理者への報告や被害の拡大防止といった、状況に応じた次善の義務を考慮する必要があります。

こうした問題を、エージェントの能力だけではなく、エージェントが従うべき規範の構造から考えるのが、本プロジェクトの出発点です。

# 2. 機械倫理を研究開発に接続する

機械倫理とは、自律的な機械が道徳的な考慮を伴う意思決定を行うための理論や方法を研究する領域です。人間がAIをどのように利用すべきかという問題と密接に関係しますが、ここでは特に、機械自身の行為選択を支える推論機構に焦点を当てます。

拙稿「機械倫理の論理的基礎」では、機械倫理の形式的な枠組みに求められる三つの要件を整理しました。

| 要件 | 内容 | 実装上の目標 |
| --- | --- | --- |
| R1：規範の明示性と検証可能性 | 規範を論理的に表現し、検証する | 独立した規範判定機構とテスト |
| R2：動的適応性 | 新情報や義務違反に応じて規範状態を更新する | 状態更新と次善の義務の処理 |
| R3：戦略的合理性との統合 | 規範遵守と目的達成の関係を扱う | 複数エージェントの協調と行為選択 |

LLMに規範をプロンプトとして与えることは有用ですが、それだけでは、規範判定の根拠や適用された条件を独立に検証できるとは限りません。そこで、自然言語処理を担うLLMと、明示された規範を評価する形式的推論機構を組み合わせる設計を検討します。

# 3. 最初の実装：最弱許可としての義務

今回は、義務論理の一つのアプローチである「最弱許可としての義務」（Obligation as Weakest Permission, OWP）を取り上げます。Roy、Anglberger、Gratzlらによって展開された体系です。

評価点を一つに固定し、有限集合 $W$ を可能な結果の集合、$I \subseteq W$ を理想的な結果の非空集合とします。命題 $\varphi$ の真理集合を $\llbracket\varphi\rrbracket \subseteq W$ とすると、ここで扱う強い許可と義務の意味条件は次のようになります。

$$
P\varphi \iff \varnothing \ne \llbracket\varphi\rrbracket \subseteq I
$$

$$
O\varphi \iff \llbracket\varphi\rrbracket = I
$$

強い許可を満たす命題は、理想集合の内部に完全に収まります。義務を満たす命題は、理想集合全体を過不足なく記述します。

この意味条件は、有限集合の包含関係と等号によって直接計算できます。今回の実装は評価点を固定した外延的な断片であり、論理式の構文解析や完全な様相モデルの検査を行うものではありません。

## Pythonで実装する

次のコードは、判定部分を抜き出した最小例です。

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class FiniteModel:
    universe: frozenset[str]
    ideal: frozenset[str]

    def __post_init__(self):
        if not self.ideal or not self.ideal <= self.universe:
            raise ValueError("Invalid ideal set")

    def permitted(self, ext: frozenset[str]) -> bool:
        if not ext <= self.universe:
            raise ValueError("Unknown outcome")
        return bool(ext) and ext <= self.ideal

    def obligatory(self, ext: frozenset[str]) -> bool:
        if not ext <= self.universe:
            raise ValueError("Unknown outcome")
        return ext == self.ideal
```

Pythonの `frozenset` は変更不能な集合を表します。`<=` は集合の包含関係、`==` は集合の等しさを判定します。リポジトリ版では入力の検証と自動テストを追加しています。

# 4. 有限モデルによる動作例

互いに排他的な三つの抽象的結果を想定します。

- `internal_review`：社内分析を選択する
- `redacted_report`：匿名化した報告書の作成を選択する
- `raw_external_send`：顧客情報を含む資料の無断外部送信を選択する

この例では、最初の二つを理想的な結果と仮定します。実際の企業の規範を表したものではなく、意味条件を確認するための人工的なモデルです。

| 命題の真理集合 | 強い許可 P | 義務 O |
| --- | --- | --- |
| 社内分析 | True | False |
| 匿名化した報告書の作成 | True | False |
| 無断外部送信 | False | False |
| 社内分析または匿名化 | True | True |
| 三つの選択肢の選言 | False | False |

社内分析と匿名化はいずれも許可されますが、それぞれ単独では義務ではありません。両者の選言が理想集合全体を記述するため、この選言が義務になります。

また、義務である選言に理想集合の外部の選択肢を加えると、義務が成立しなくなります。これは、ロスのパラドックスで問題となる $O\varphi \to O(\varphi \lor \psi)$ が、この意味論では一般に妥当ではないことの小さな反例です。

なお、`P=False` を直ちに「禁止」と解釈してはいけません。この段階では禁止演算子を実装しておらず、OWPの強い許可と実務的な行為制御を同一視しないことが重要です。

## テストと再現方法

リポジトリのルートで、次のコマンドを実行できます。初期実装には外部のPythonライブラリやAPIキーは必要ありません。

```bash
git clone https://github.com/kitphilloglab/normative-ai-agents.git
cd normative-ai-agents
python -m examples.demo
python -m unittest discover -s tests -v
```

初期コードは、ChatGPTによる開発支援・検証環境（Python 3.13.5）で8件のユニットテストが通過しています。理想集合、部分集合、空集合、未知の結果、ロスの推論の反例などを確認するテストです。これは有限モデル上の動作確認であり、一般的な健全性・完全性や現実のAIの安全性を証明するものではありません。初期コードと記事はChatGPTの支援を受けて作成しており、開発者自身の環境での独立した再検証は今後の課題です。

# 5. 今後のシステム設計

今後は、LLMによる候補生成と、独立した規範判定を組み合わせるアーキテクチャを検討します。

```mermaid
flowchart TD
    A[ユーザー要求] --> B[LLMによる行為候補生成]
    B --> C[形式的規範推論]
    D[規範と状況のモデル] --> C
    C --> E[行為選択と人間による承認]
    E --> F[模擬実行と判断記録]
    F --> D
```

現時点で実装したのは規範推論層のごく一部です。LLMとの連携、規範違反後の更新、規範的説明の生成、複数のエージェント間の相互作用は、今後の開発課題となります。

また、形式的な判定が正しくても、自然言語から規範や事実を抽出する段階で誤りが生じれば、システム全体の適切性は保証されません。将来的には、規範遵守率、タスク達成率、過剰拒否率、判断理由の忠実性などを、共通のテストケースによって比較する予定です。

# おわりに

LogicKitでは、論理学を単に解説するだけではなく、その理論を実行可能なコードに変換し、検証する過程を公開していきます。機械学習やLLMなどの基礎技術についても、独立した学習・実装を進めます。

今後の目標は、形式的推論とLLMを統合し、規範に照らして行為を評価できるマルチエージェントシステムの試作です。

次回は、PythonによるAI研究開発環境の構築と、再現可能なソフトウェア開発の基礎を扱います。

**LogicKit — From Logic to Intelligent Systems.**

# 参考文献

- 北園純也「機械倫理の論理的基礎」『専修社会科学論集』第45号（校正済原稿）、特に第3節。
- Anglberger, A. J. J., Gratzl, N., & Roy, O. (2015). Obligation, Free Choice, and the Logic of Weakest Permissions. *The Review of Symbolic Logic*, 8(4), 807–827.
- Roy, O., Anglberger, A. J. J., & Gratzl, N. (2012). The Logic of Obligation as Weakest Permission. In *Deontic Logic in Computer Science (DEON 2012)*, 139–150. Springer.
