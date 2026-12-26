# ComfyUI 本体の変更管理

[本体フォーク](https://github.com/toshi-ymzk/ComfyUI) の `master` は公式の `upstream/master` に追従します。普段は `develop` を使います。独自ノードはこのリポジトリの `main` で管理します。

## 取り込んだPR

| PR | 元コミット | 変更内容 |
| --- | --- | --- |
| [#15902](https://github.com/Comfy-Org/ComfyUI/pull/15902) | `613e7b068a08` | MiniMax H3 VAE の時間方向のゼロ埋めを `torch.cat` に変更。現行の `front` を使い、単一フレームと融合処理の分岐を維持 |
| [#15926](https://github.com/Comfy-Org/ComfyUI/pull/15926) | `bce857c22116` | 画像のみ、画像とキャプションの両方で、フォルダ内のファイルを名前順に読み込む。Kohya 形式のサブフォルダにも適用 |
| [#17127](https://github.com/Comfy-Org/ComfyUI/pull/17127) | `914fa9619726`, `096d3c25706e` | Train LoRAのalpha指定と再開時の復元 |
| [#18563](https://github.com/Comfy-Org/ComfyUI/pull/18563) | `397664f6d284` | バケット学習、複数解像度の学習で潜在表現を変換 |

新しいPRを採用する際は差分と依存関係を確認し、`git cherry-pick -x` で原作者と元コミットを記録します。公式へのマージ後は動作を比較し、重複した変更を外します。

## 独自の変更

- LoRA学習の潜在表現変換を検証するテスト、Make Training Dataset の解像度指定
- Load Image-Text (from Folder) の出力フォルダ対応とキャッシュ更新
- MiniMax H3 の MPS 用タイル処理（連続配置とキャッシュ解放）、Wan の MPS 用パディング処理
- MPS 利用時にメッシュのベイクを CPU で実行し、BVH 探索中のキャンセルに対応

## 更新

ComfyUI で `origin` を個人のフォーク、`upstream` を公式に設定します。実行中の処理を終了し、作業ツリーをクリーンにしてから、ComfyUI-Custom のルートで以下を実行します。

```sh
./update.sh /path/to/ComfyUI
```

スクリプトはローカルの master を早送りし、develop をリベースします。リベース中の競合を解決したら ComfyUI 側で `git rebase --continue`、中止する場合は `git rebase --abort` を実行します。

依存関係の差分、テスト、起動を確認後、ComfyUI 側で `git push origin master` を実行します。develop は通常の push を試し、履歴を書き換えた場合のみリモートに未反映の作業がないことを確認して `git push --force-with-lease origin develop` を使います。
