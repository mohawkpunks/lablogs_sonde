# lablogs_sonde

**日本語** | [English](#english)

## 日本語

日本の気象庁が使っている **明星電気 iMS-100** ラジオゾンデのデータを、
[SondeHub](https://sondehub.org)（世界中のラジオゾンデを地図で見られるサービス）に送るための小さなプログラムです。

### なぜ作ったのか（日本のユーザー向け）

- SondeHub に参加する一般的な方法は、公式ソフト **radiosonde_auto_rx** を使うことです。
  しかし auto_rx は主に **RTL-SDR / Airspy** 向けで、**HackRF などでは使えません**。
- 日本のゾンデ（iMS-100）は海外ではほとんど使われていない機種で、世界的に見ると受信している人が多くありません。
- このプログラムは、[rs1729/RS](https://github.com/rs1729/RS) の `meisei100mod`（auto_rx と同じデコーダ）で
  自分で解読したデータを、SondeHub の形式に変換して送ります。
  **HackRF など手持ちの機材で、日本のゾンデのデータを SondeHub に提供したい人**のためのものです。

### 特徴

- **送信だけ**を行います（`PUT /sondes/telemetry`）。SondeHub からデータを取得することはありません。
- 15 秒以上の間隔でまとめて送ります。
- **受信局の位置（自宅の場所）は送りません。**
- シリアル番号がわかるまでのフレームや、位置がおかしいフレームは送りません。
- 時刻はゾンデが送ってきた時刻を使います（PC の時計は使いません）。
- `--send` を付けない限り、実際には送信しません（何を送るかの表示だけ）。
- Python 3 だけで動きます（追加のインストール不要）。

### RTL-SDR をお持ちの方へ

公式ソフト [radiosonde_auto_rx](https://github.com/projecthorus/radiosonde_auto_rx) は **iMS-100 にも対応**しています。
RTL-SDR や Airspy をお持ちなら、auto_rx を使うのがいちばん簡単で確実です。
このプログラムは、auto_rx が対応していない SDR（HackRF など）を使う方向けです。

### 動作環境

- 作者の環境：**Debian 13**（Python 3.13、HackRF One / PortaPack Mayhem の HackRF モード）
- `lablogs_sonde.py` は Python 3 の標準機能だけで動くので、OS にはあまり左右されません。
- ただし、受信からデコードまでのコマンド（`hackrf_transfer`、`sox`、`meisei100mod` をパイプでつなぐ部分）は
  **Linux 向け**に書いています。Ubuntu や Raspberry Pi OS など、Debian 系ならほぼそのまま動くはずです。
  Windows では WSL などが必要になります（未確認）。

### 準備（Debian / Ubuntu の場合）

```
# 1. 必要なソフトを入れる
sudo apt install -y git build-essential hackrf sox python3

# 2. デコーダ（rs1729/RS）をダウンロードして組み立てる
git clone https://github.com/rs1729/RS.git
cd RS/demod/mod
make
# → このフォルダに meisei100mod ができます

# 3. lablogs_sonde をダウンロードする
#    GitHub の緑の「Code」ボタン →「Download ZIP」で展開するか、次のコマンドで
cd ~
git clone https://github.com/mohawkpunks/lablogs_sonde.git
```

下の使い方の `meisei100mod` は、2 で作ったファイルの場所（例：`~/RS/demod/mod/meisei100mod`）に読み替えてください。

### 使う前に必ず読んでください

- **局名は自分で決めて `--callsign` で指定してください。** SondeHub の地図に表示されます。
  アマチュア無線のコールサインでも、ニックネームでも構いません。
- SondeHub は、データの品質を守るため、新しいソフトからの送信を**最初は受け付けない**方針です。
  このソフトが SondeHub に許可されているかどうかは、SondeHub の案内を確認してください。
- SondeHub は無料で運営されています。問い合わせで運営の方の負担を増やさないよう、
  まず `--send` なしの試運転で十分に確認してから使ってください。

### 使い方

```
# デコード結果をファイルに変換する（送信しない）
python3 lablogs_sonde.py convert --callsign あなたの局名 decoded.txt out.json

# HackRF で受信しながら、送る内容を表示する（試運転・送信しない）
hackrf_transfer -r - -f 405680000 -s 2000000 -a 1 -l 40 -g 30 \
 | sox -t raw -r 2000000 -e signed -b 8 -c 2 - -t wav -r 96000 -e signed -b 16 -c 2 - \
 | meisei100mod --IQ 0.2083 --ims100 --ptu --ecc --json \
 | python3 lablogs_sonde.py live --callsign あなたの局名

# 本番（SondeHub に送信する）
... | python3 lablogs_sonde.py live --callsign あなたの局名 --send
```

この例は 405.700 MHz のゾンデを、20 kHz ずらした中心周波数で受信する設定です（HackRF の中心に出るノイズを避けるため）。

### 作者について

作者の局は **PUNK-LAB**（千葉県）。HackRF One ＋ディスコーンアンテナで、館野（つくば）から放球されるゾンデを受信しています。
プログラミングの専門家ではなく、AI アシスタントの手を借りて作り、自分でテストしてから使っています。

---

## English

A small uploader that sends telemetry from **Meisei iMS-100** radiosondes, used by the Japan Meteorological Agency,
to [SondeHub](https://sondehub.org).

### Why (for users in Japan)

- The usual way to contribute to SondeHub is **radiosonde_auto_rx**, which mainly supports **RTL-SDR / Airspy**
  and **does not support HackRF**.
- The iMS-100 is rarely used outside Japan, so few stations receive it.
- This tool takes data decoded with [rs1729/RS](https://github.com/rs1729/RS) `meisei100mod` (the same decoder auto_rx uses)
  and uploads it in the SondeHub telemetry format. It is meant for people in Japan who want to contribute iMS-100 data
  with their own equipment such as a HackRF.

### Features

- **Upload only** (`PUT /sondes/telemetry`). It never queries SondeHub.
- Batched uploads, every 15 s or more.
- **The station position is never uploaded.**
- Frames are skipped until the serial number is known, and frames without a valid position are skipped.
- `datetime` is the sonde time from the decoder, never the local system time.
- Nothing is sent unless `--send` is given (dry run by default).
- Python 3 standard library only.

### If you have an RTL-SDR

The official [radiosonde_auto_rx](https://github.com/projecthorus/radiosonde_auto_rx) **supports the iMS-100**.
If you have an RTL-SDR or Airspy, auto_rx is the easiest and most reliable choice.
This tool is for SDRs that auto_rx does not support, such as the HackRF.

### Environment

- Author's setup: **Debian 13** (Python 3.13, HackRF One / PortaPack Mayhem in HackRF mode)
- `lablogs_sonde.py` uses only the Python 3 standard library, so it should not depend much on the OS.
- The receive-and-decode pipeline (`hackrf_transfer`, `sox`, `meisei100mod`) is written for **Linux**.
  Debian-based systems such as Ubuntu and Raspberry Pi OS should work as-is. Windows would need WSL or similar (untested).

### Setup (Debian / Ubuntu)

```
sudo apt install -y git build-essential hackrf sox python3
git clone https://github.com/rs1729/RS.git
cd RS/demod/mod && make          # builds meisei100mod here
cd ~ && git clone https://github.com/mohawkpunks/lablogs_sonde.git
```

### Before use

- **Choose your own station name and pass it with `--callsign`.** It is shown on the SondeHub map.
- SondeHub blocks new software types by default to protect data quality. Check SondeHub's guidance on whether this software is allowed.
- SondeHub is run for free. Please test with a dry run first, and avoid adding to the maintainers' support load.

### Usage

```
python3 lablogs_sonde.py convert --callsign YOURNAME decoded.txt out.json
... | meisei100mod --IQ 0.2083 --ims100 --ptu --ecc --json | python3 lablogs_sonde.py live --callsign YOURNAME          # dry run
... | meisei100mod --IQ 0.2083 --ims100 --ptu --ecc --json | python3 lablogs_sonde.py live --callsign YOURNAME --send   # upload
```

### Author

Station **PUNK-LAB** (Chiba, Japan), HackRF One + discone, receiving JMA Tateno launches (around 405 MHz).
Written by a hobbyist with the help of an AI assistant, and tested before use.

## License

MIT
