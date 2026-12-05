---
title: "PythonによるAI研究開発環境の構築：uv・pyproject.toml・Ruff"
emoji: "🛠️"
type: "tech"
topics: ["python","uv","linux","ruff","git"]
published: true
---

# はじめに

LogicKitの研究開発記録、第2回です。[第1回](https://github.com/kitphilloglab/normative-ai-agents/blob/main/articles/logickit-normative-ai-agents-01.md)では、最弱許可としての義務（OWP）の有限モデルをPythonで実装しました。今回は、その実装を継続的に発展させるための開発環境を設計します。

AI研究開発では、コードが一度動くことと、別の環境でも同じ手順で動くことは異なります。依存ライブラリのバージョン、Pythonのバージョン、実行手順、評価用データなどを管理しなければ、実験の失敗がアルゴリズムの欠陥なのか環境差なのかを判断できません。

本記事の対象は、[Normative AI Agents](https://github.com/kitphilloglab/normative-ai-agents)です。これからLLMや規範推論を統合することを見据え、まず小さなPythonプロジェクトの基盤を整備します。

# 1. 開発環境を構成する四つの要素

| 要素 | 役割 |
| --- | --- |
| Python | プログラムの実行環境 |
| uv | 仮想環境と依存関係の管理 |
| Ruff | 静的なコード品質チェックと整形 |
| Git | ソースコードと設定の変更履歴 |

依存関係の管理とバージョン管理は別の問題です。Gitで同じソースコードを取得できても、異なる依存ライブラリがインストールされれば動作が異なる可能性があります。逆に、依存関係を固定しても、ソースコードの変更履歴が失われれば実験を再現できません。

# 2. WindowsとLinuxの開発環境

WindowsでもPython開発は可能です。今回はLinux上のCIとの環境差を小さくする選択肢としてWSL2を紹介します。WSL2は必須ではありません。

管理者権限のPowerShellで、未導入の場合に次を実行します。

```powershell
wsl --install -d Ubuntu
```

必要な再起動とUbuntuの初期設定を済ませたら、Ubuntuのターミナルを開きます。以降のコマンドはLinuxのシェルを想定しています。

```bash
sudo apt update
sudo apt install -y git curl
git --version
```

uvは[公式インストール手順](https://docs.astral.sh/uv/getting-started/installation/)に従って導入してください。インストールスクリプトを利用するときは配布元と内容を確認します。

```bash
uv --version
uv python install 3.13
```

WindowsとLinuxのファイルシステムをまたぐと、権限やパス、改行コードなどの違いが現れることがあります。WSL2を利用する場合、作業ディレクトリをLinux側のホームディレクトリに置くと扱いやすくなります。

# 3. pyproject.tomlによるプロジェクト管理

以前は、Pythonのプロジェクトで依存関係やテスト設定を別々のファイルに記述することが一般的でした。現在では、pyproject.tomlを中心に複数の開発ツールの設定を管理できます。

本プロジェクトでは次の設定を追加します。

```toml
[project]
name = "normative-ai-agents"
version = "0.1.0"
description = "Finite normative reasoning and agent research prototype"
requires-python = ">=3.11"
dependencies = ["pydantic>=2.7,<3"]

[dependency-groups]
dev = ["pytest>=8,<10", "ruff>=0.9,<1"]

[tool.uv]
package = false

[tool.ruff]
target-version = "py311"
line-length = 100

[tool.pytest.ini_options]
testpaths = ["tests", "quality_tests"]
```

Pydanticは次回以降の構造化データ検証に使用する実行時依存関係です。pytestとRuffは開発時に必要なため、devグループに分離します。今回のプロトタイプは配布パッケージを作成せず、リポジトリのルートから実行する設計としています。

設定したバージョン範囲だけでは、実際に解決されるすべての間接依存関係が固定されるわけではありません。

# 4. uvによる環境の同期

```bash
git clone https://github.com/kitphilloglab/normative-ai-agents.git
cd normative-ai-agents
uv sync --python 3.13
uv run python --version
uv run python -m examples.demo
```

uv syncは依存関係を解決し、プロジェクトの仮想環境を同期します。uv runを使うことで、シェルで仮想環境を手動で有効化しなくてもプロジェクトの環境でコマンドを実行できます。

依存関係を厳密に管理する段階では、uv lockによって生成されるuv.lockをGitで管理し、CIでuv sync --lockedを用います。--lockedは設定とロックファイルの不整合を検出するために利用できます。

今回の公開設定にはまだ検証済みのuv.lockを含めていません。したがって、現段階では同じバージョン範囲を共有する基盤を整備したのであって、完全に固定された環境を達成したわけではありません。

# 5. Ruffによる品質管理

```bash
uv run ruff check normative_ai tests quality_tests examples
uv run ruff format --check normative_ai tests quality_tests examples
```

checkは選択された規則に基づく静的検査を行い、format --checkは整形が必要かを確認します。自動修正を行う場合は、差分を確認できる状態で実行します。

```bash
uv run ruff check --fix normative_ai tests quality_tests examples
uv run ruff format normative_ai tests quality_tests examples
git diff
```

Ruffは型検査器ではありません。また、整形済みであることは意味論的に正しいことを意味しません。例えば、義務の判定に集合の等号ではなく包含関係を用いる誤りは、通常のリンターでは発見できない可能性があります。こうした問題にはテストや形式的検証が必要です。

# 6. Gitで記録するもの

ソースコード、テスト、設定ファイル、実験の実行手順はGitに登録します。一方、仮想環境、Pythonのキャッシュ、APIキーを含む.envなどは登録しません。

```gitignore
.venv/
__pycache__/
*.py[cod]
.env
.env.*
!.env.example
.pytest_cache/
```

将来的にLLM APIを利用する場合には、キーをソースコードやZenn記事に記載せず、環境変数から読み込みます。既に秘密情報をコミットした場合は、ファイルを削除するだけでなく、キーの無効化・再発行も必要です。

# 7. 再現性の段階

再現性には複数の水準があります。コードが共有されていること、依存関係が管理されていること、同じ入力と評価手順が共有されていること、実験結果が独立に再現されることは区別すべきです。

LLMを扱う段階では、さらにモデル名・バージョン、プロンプト、サンプリング設定、実行時刻、評価データの版などを記録します。外部APIの内部状態まで固定できない場合には、その限界も明記します。

今回の確認環境ではPython 3.13.5とuv 0.10.0が利用可能でした。既存の有限モデルのデモを実行できています。ただし、WSL2上での新規構築、uvによるオンライン依存解決、Ruffの実行はこの執筆環境では検証していません。

# おわりに

開発環境の整備は、研究成果そのものではありません。しかし、実験結果を他者が検証するために欠かせない基盤です。次回は、有限モデルを直接呼び出すだけの構成から、型付きの候補生成・規範評価インターフェースへと発展させます。

本記事と設定ファイルはAIによる開発支援を利用して作成しています。実行環境の制約と未検証部分を明示し、今後の独立した再現確認につなげます。

# 参考資料

- [uv Documentation](https://docs.astral.sh/uv/)
- [Ruff Documentation](https://docs.astral.sh/ruff/)
- [Python Packaging User Guide: pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
- [Microsoft: WSLのインストール](https://learn.microsoft.com/ja-jp/windows/wsl/install)
