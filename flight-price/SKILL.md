---
name: flight-price
description: 查询实时机票价格、按出发日期比价，或设置航班降价监听。通过 OpenCode Browse 读取公开航班报价，可按航线、机场、航班号、直飞、舱位和币种筛选。
---

# 航班价格查询

## 定义查询条件

从请求和会话确定机场或城市、出发日期、单程或往返，以及用户指定的航班号和直飞条件。往返分别核对两个航段。未指定舱位和人数时，默认经济舱、成人 1 人，并在结果里注明。人民币报价优先将售票网站的显示币种设为 CNY。只给出航班号时，先用航班时刻资料核对目标日期和机场，再去售票页查询价格。

## 使用脚本查询指定航班

用 [`scripts/flight_x.py`](scripts/flight_x.py) 批量查询 Trip.com 上指定航班的直飞、单程、成人 1 人、经济舱报价。需要 Python 3.10+ 和已连接 Chrome 扩展的 OpenCode Browse CLI。先运行 `browse status` 检查连接。未提供航班号、查其他舱位或人数、查询往返、或页面结构无法核对时，使用下面的网页查询流程。

在技能目录运行。将航线、机场、航班号和日期换成当前请求的值。

```bash
python3 scripts/flight_x.py \
  --search-url https://www.trip.com/chinaflights/beijing-to-shanghai/tickets-bjs-sha/ \
  --origin PEK --destination SHA --flight CA1501 --currency CNY \
  2030-06-01 2030-06-02

python3 scripts/flight_x.py \
  --search-url https://www.trip.com/chinaflights/beijing-to-shanghai/tickets-bjs-sha/ \
  --origin PEK --destination SHA --flight CA1501 \
  --range 2030-06-01 2030-06-03
```

| 参数 | 用法 |
| --- | --- |
| `--search-url URL` | 从 Trip.com 确认的公开航线页地址，去掉查询字符串及片段。 |
| `--origin IATA` / `--destination IATA` | 实际起降机场三字码。例中航线页使用城市码 BJS，实际出发机场为 PEK。 |
| `--flight NUMBER` | 含航司代码的航班号，如 `CA1501`。 |
| `--currency ISO` | 页面展示币种，默认 `CNY`。 |
| `YYYY-MM-DD ...` | 指定一个或多个出发日期，允许北京时间当天。 |
| `--days N` | 从北京时间明天起查 N 天，如 `--days 7`。 |
| `--range START END` | 查询含端点的日期区间，跳过北京时间今天及过去日期，如 `--range 2030-06-01 2030-06-03`。 |
| `--llm-audit` | 将最低一笔已核实报价的页面原文发给配置的模型复核。 |

运行 `python3 scripts/flight_x.py --help` 可查看参数和示例。每次选择一种日期写法。脚本逐日向标准输出写入 JSON Lines。`quoted` 含报价、页面原文和来源 URL，`unverified` 表示未核实，`error` 表示查询失败。保留本轮已核实的报价。

启用复核时，通过环境变量配置以下值。若网关要求认证，从凭据管理器注入 `FLIGHT_LLM_API_KEY`。

| 环境变量 | 用法 |
| --- | --- |
| `FLIGHT_LLM_URL` | 完整的 Chat Completions URL。支持 HTTPS 或本机回环 HTTP。 |
| `FLIGHT_LLM_MODEL` | 网关接受的模型名。 |
| `FLIGHT_LLM_API_KEY` | 网关使用的 Bearer 密钥，认证时设置。 |

```bash
export FLIGHT_LLM_URL="https://gateway.example.com/v1/chat/completions"
export FLIGHT_LLM_MODEL="your-model-id"
python3 scripts/flight_x.py \
  --search-url https://www.trip.com/chinaflights/beijing-to-shanghai/tickets-bjs-sha/ \
  --origin PEK --destination SHA --flight CA1501 --days 7 --llm-audit
```

复核结果 `llm_audit` 写入标准错误。报价以 Browse 核对的页面数据为准。

## 读取并核对网页报价

1. 航班网页仅通过 OpenCode 官方 Browse 访问。已有 Browse MCP 时可直接调用，也可用本机 `browse` CLI。CLI 先运行 `browse status` 核对 Chrome 扩展连接。用新开的标签页访问用户指定的售票网站，未指定时先试 Trip.com。限制标签页导航到该网站，用完关闭本次新开的标签页。
2. 在公开搜索表单填写行程条件，或打开网站已核实的搜索链接。等动态结果加载，用 `browse snapshot` 检查页面。结果或航班号不在快照里时，用 `browse eval` 仅提取可见航班详情、对应报价卡及其无障碍标签。需要时打开公开航班详情。访问受阻或需要登录、验证码时，报告该来源无法核实。查价操作止于公开报价页。
3. 从同一航班详情和报价卡确认日期、机场、起降时间、航班号、经停情况、舱位和币种。网站有时高亮另一张卡，用日期和起降时间匹配详情，并核对实际承运和销售航班号。用户要求直飞时，只收录页面明确显示无经停的航段。指定航班号时，确保该号出现在详情里。金额必须来自对应的报价卡或舱位详情，城市路线最低价、日历价和代码共享报价须有独立证据才能作为目标航班报价。
4. 报告出发日期、起降时间、机场、航班号、票价、币种、人数与舱位，并附来源链接和查询时间。分清单人价和合计价，税费或结算口径只有页面明确时才注明。相同口径的多日结果可以比较差额。缺少可靠报价时标记未核实，只有页面明确显示无票时才报告售罄。

## 定期监听

用户要求持续监听、降价通知或定期检查时，读[定期监听](references/monitoring.md)。单次查询和手动测试直接返回结果。
