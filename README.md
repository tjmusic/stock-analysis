# 老虎港股免费历史行情验收

默认标的：腾讯 00700、中芯国际 00981、MiniMax 00100、智谱 02513。脚本只查询已开通的历史额度和指定交易日的 1 分钟 K 线。不会抢占实时行情主设备，不请求付费逐笔或盘口，也不调用交易、订单、资产或持仓接口。

## 使用

1. 在 Tiger 开发者中心确认 OpenAPI 已开通，并查看历史股票／ETF 剩余额度。额度按过去 30 天查询的不同标的计算，不是请求次数。建议先用一只验证。
2. 将开发者配置按官方说明放在仓库外的私有目录，例如 `~/.tigeropen/tiger_openapi_config.properties`，限制文件访问权限。不要上传私钥、令牌、账户配置或行情输出。
3. 在一个已结束的港股全日市运行：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python quote_check.py --date 2026-12-11 --symbols 02513 > quote-check.json
```

省略 `--symbols` 可检查默认四股。日期须换成目标交易日；当天至少等到香港时间 16:12，再检查行情供应商是否已发布完整数据。

## 如何看结果

- 每个标的单独发起日期请求，不与分页或时间段条件混用。空结果不通过，不能拿接口返回成功当数据齐全。退出码 0 表示额度请求无异常、各标的返回非空，并不等于每分钟都齐全；1 表示查询错误或无数据，2 为初始化或参数错误。
- 缺口以正常全日市开盘标记计算、不含午休。若核实供应商使用分钟结束时刻标签，指定 `--bar-label end`。停牌、半日市、休市、无成交和供应商规则都可能导致缺分钟；本工具不自动判断原因。
- `request_ms` 是请求耗时，不是交易所至本端的行情推送延迟；此版本不验收实时逐笔和盘口。
- 测试不使用真实凭据，也不会发请求。真实验收需在有权限的环境中另跑。

参考：[老虎行情权限](https://docs-en.itigerup.com/docs/permission) · [证券行情接口](https://docs-en.itigerup.com/docs/quote-stock) · [行情客户端初始化](https://docs-en.itigerup.com/docs/quote-common)
