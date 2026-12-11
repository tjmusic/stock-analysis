# 老虎港股行情验收

只查询腾讯 00700、中芯国际 00981、MiniMax 00100、智谱 02513 的行情。使用 Tiger 官方 Python SDK 的 QuoteClient，不接入交易、订单、资产或持仓接口。首次只测数据，不产生投资信号。

## 使用

1. 在 Tiger 开发者中心开通 OpenAPI；如果要验证逐笔和盘口，确认实际具备 **HK Stock L2**。App 权限不等于 API 权限。
2. 将开发者配置按官方说明放在仓库外的私有目录，如 `~/.tigeropen/tiger_openapi_config.properties`，限制文件访问权限。不要将私钥、配置或行情结果上传 GitHub。
3. 在一个正常全日市的港股交易时段运行：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python quote_check.py --config-dir ~/.tigeropen > quote-check.json
```

## 如何看结果

- `request_ms` 是本端调用耗时。 `latest_trade_age_ms` 是最后一笔成交到接收的时间差，受无成交、时钟偏差和盘段影响，**不是**已测得的数据推送延迟。盘口响应无已验证的交易所时间戳，报告为 null。
- 分钟统计默认用左标记，若以非整点时段核对后发现供应商采用右标记，加 `--bar-label end`。缺分钟可能是零成交、节假日、半日市、停牌或权限限制；本工具的日历仅覆盖普通全日市，不把缺口自动归因为掉线。
- 逐笔只检查每只股票返回的最近样本内的索引缺口、重复和最新时间；不声称覆盖全天。主动买卖标签不是机构身份。
- 一个接口错误不会掩盖其余结果。无权限或配置错误应对照开发者中心及供应商日志检查。退出码 0 仅代表调用未抛异常，不代表权限、实时性或覆盖已经验收；1 为调用错误，2 为初始化或参数错误。
- 离线测试不使用真实账户，也不会发请求。账户验收需在实际使用环境和有权限时另跑。

参考：[老虎行情权限](https://docs-en.itigerup.com/docs/permission) · [证券行情接口](https://docs-en.itigerup.com/docs/quote-stock) · [官方 SDK](https://github.com/tigerfintech/openapi-python-sdk)
