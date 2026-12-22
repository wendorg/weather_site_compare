# そらくらべ

神奈川（横浜）を初期表示に、静岡（静岡市）、東京、大阪、名古屋、福岡の天気を比較するWebアプリです。

## [公開アプリを開く](https://wendorg.github.io/weather_site_compare/)

GitHub Actions で毎時7分・37分に6都市のデータ取得と Pages への公開を予定しています。実行が遅れることがあります。公開版で現在地を選ぶと、座標を小数第2位に丸め、ブラウザから Open-Meteo に直接送ります。

## ローカル起動

Python 3.9以上と curl を用意して、次のコマンドを実行します。

```sh
git clone https://github.com/wendorg/weather_site_compare.git
cd weather_site_compare
python3 server.py
```

[ブラウザで開く](http://127.0.0.1:8765/)。終了するにはターミナルで Ctrl+C を押します。予報の取得にはインターネット接続が必要です。Pythonサーバーを使うため、GitHub Pagesだけでは動作しません。

## 予報データ

- 今日・明日・週間（7日間）は [Yahoo!天気](https://weather.yahoo.co.jp/)、[tenki.jp](https://tenki.jp/)、[ウェザーニュース](https://weathernews.jp/)、[気象庁](https://www.jma.go.jp/bosai/forecast/)、[Open-Meteo](https://open-meteo.com/) を比較します。
- 1時間ごとは tenki.jp と Open-Meteo の今日・明日を日本時間で表示します。
- 日別の降水確率は取得できた時間帯の最大値です。地点や対象時間は配信元によって異なります。週間の天気は一部簡略化しています。
- 公開ページの構成変更や通信状況によって取得できない場合があります。利用・再配信の際は各配信元の利用条件を確認してください。

## 現在地

ローカル版で「現在地」を選ぶとブラウザの位置情報を使用し、緯度・経度を小数第2位に丸めてローカルサーバー経由で Open-Meteo に送ります。対応地点から約10km以内では近隣の予報も比較できます。それ以外は Open-Meteo のみを表示します。

## 全国の市区町村

「全国から選ぶ」で都道府県を選ぶか、地名・読みを検索します。市区町村の役所付近の予報は Open-Meteo から取得します。比較対象の6地点から約10km以内では近隣地点の予報も表示します。

地点データは [Code for FUKUI / localgovjp](https://github.com/code4fukui/localgovjp)（CC0）の名称、読み、座標、自治体コードを抽出・加工しました。
