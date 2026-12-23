# そらくらべ

全国の市区町村で天気を比較するWebアプリです。初回は現在地、次回から前回の選択を表示します。

## [公開アプリを開く](https://wendorg.github.io/weather_site_compare/)

GitHub Actions で毎時7分・37分に全国142予報区と6都市のデータ取得と Pages への公開を予定しています。実行が遅れることがあります。公開版で現在地を選ぶと、座標を小数第2位に丸め、ブラウザから Open-Meteo に直接送ります。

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

「現在地」を選ぶと座標を小数第2位に丸め、ブラウザから Open-Meteo に送ります。国内4サイトは最寄りの市区町村役場に対応する予報区を使用します。

## 全国の市区町村

「全国から選ぶ」で都道府県を選ぶか、地名・読みを検索します。前回の選択はブラウザの localStorage に保存します。現在地の座標は保存しません。初回はブラウザに位置情報の利用をリクエストし、取得できない場合は神奈川（横浜）を表示します。

全国の市区町村について Open-Meteo は役所付近、国内4サイトは対応する予報区またはその代表地点の予報です。週間はより広い地域の予報となる場合があります。1時間ごとは tenki.jp と Open-Meteo を比較します。

地点データは [Code for FUKUI / localgovjp](https://github.com/code4fukui/localgovjp)（CC0）を加工し、浜松市の区を更新しました。地域対応表は[気象庁の予報区データ](https://www.jma.go.jp/bosai/forecast/const/forecast_area.json)と各サイトの地域区分を照合して作成しました。

## 予報分析

天気の最初の分類で最多の件数を、分類できた件数で割って一致率を算出します。的中率とは異なります。気温・降水確率の差は項目ごとに欠測値を除き、2件以上ある場合に集計します。週間タブの日付を選ぶと、その日の分析が表示されます。時間別タブでは2サイトの降水確率の差が最大の時間を表示します。
