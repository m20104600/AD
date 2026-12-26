# Egern 适配模块

原作者均为 **TG@ZenMoFiShi**（[ZenmoFeiShi/Qx](https://github.com/ZenmoFeiShi/Qx)），本仓库仅做 Egern 适配，原作权利归原作者。模块会自动加载脚本，无需单独安装 JS；更新时刷新模块，未生效可删除后用原 URL 重新添加。

## 腾讯视频净化

1. 在 **Egern → 模块 → `+` → 从 URL 添加**，粘贴下面的模块链接：

```
https://raw.githubusercontent.com/m20104600/AD/main/modules/txvideo-ad.egern.yaml
```

2. 启用模块和 **HTTPS 解密（MITM）**，安装并信任 Egern CA 证书。
3. 关闭重复的腾讯视频重写规则，断开重连 Egern，再重新打开腾讯视频。

来源：[TxvideoAD.snippet](https://github.com/ZenmoFeiShi/Qx/blob/main/TxvideoAD.snippet) · [Txvideoad.js](https://github.com/ZenmoFeiShi/Qx/blob/main/Txvideoad.js)

## QQ音乐签到与金币领奖

自动金币签到、领取已可领的金币任务奖励、自动获取并刷新 ck。任务需在 QQ 音乐 App 内完成，脚本只领取已可领的奖励（上游 v2 起的行为）。

1. 在 **Egern → 模块 → `+` → 从 URL 添加**，粘贴下面的模块链接：

```
https://raw.githubusercontent.com/m20104600/AD/main/modules/qqmusic.egern.yaml
```

2. 启用模块和 **HTTPS 解密（MITM）**，安装并信任 Egern CA 证书，断开重连 Egern。
3. 打开 **QQ 音乐 App**，进入金币签到页，自动保存登录凭证。
4. 之后每 5 分钟自动运行一次（原 QX 定时任务节奏，脚本自带防重入锁和 50 秒时间预算）；也可以在 Egern 里手动运行「QQ音乐·立即运行」立即执行。

Shadowrocket（小火箭）版模块链接（配置 → 模块 → 右上角 `+` → 粘贴链接，启用模块和 HTTPS 解密、安装并信任证书后，打开 QQ 音乐金币签到页抓 ck，之后每 5 分钟自动运行）：

```
https://raw.githubusercontent.com/m20104600/AD/main/modules/qqmusic.shadowrocket.module
```

说明：

- 还没抓到 ck 时，定时任务的「没有本机登录状态」通知 3 小时内只发一次，不会每 5 分钟刷屏；手动运行不受此限制。
- ck 过期或任务通知提示续期材料失效时，重新打开一次 QQ 音乐金币签到页即可重新抓取。
- v2 起不再需要 `tmead.y.qq.com` 直连放行，MITM 只剩 `u6.y.qq.com`。

## 上游自动同步

两个模块都接了自动同步（GitHub Actions 每 6 小时检查一次上游 ZenmoFeiShi/Qx）：

- 上游只是脚本逻辑更新、重写规则和 MITM 域名没变：自动重新构建、跑全部测试和模块校验，全部通过才发布；Egern 里模块和脚本的更新间隔都是 1 小时，刷新模块即可拿到新版，不用重新添加。
- 上游改了重写规则、MITM 域名，或用了 Egern 兼容层没覆盖的新 QX 接口：同步自动停下并开 issue 报警，不发布，等人工适配后再更新。

来源：[qqmusic.snippet](https://github.com/ZenmoFeiShi/Qx/blob/main/docs/qx/qqmusic.snippet) · [qqmusic.js](https://github.com/ZenmoFeiShi/Qx/blob/main/qqmusic.js)
