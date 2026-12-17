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

## QQ音乐金币任务

自动金币签到、自动金币任务、自动获取 ck、自动刷新 ck。

1. 在 **Egern → 模块 → `+` → 从 URL 添加**，粘贴下面的模块链接：

```
https://raw.githubusercontent.com/m20104600/AD/main/modules/qqmusic.egern.yaml
```

2. 启用模块和 **HTTPS 解密（MITM）**，安装并信任 Egern CA 证书，断开重连 Egern。
3. 打开 **QQ 音乐 App**，进入金币签到页，自动保存登录凭证；视频任务的广告模板会在打开视频任务时一并保存。
4. 之后每 5 分钟自动运行一次全部任务（原 QX 定时任务节奏，脚本自带防重入锁）；也可以在 Egern 里手动运行「QQ音乐·立即运行全部任务」立即执行。

说明：

- `tmead.y.qq.com` 走直连已内置在模块里（DIRECT 规则，脚本请求同样强制直连）；如果你的主配置有更高优先级的分流把该域名走了代理，仍需在本地手动放行直连。
- 还没抓到 ck 时，定时任务的「尚未获取凭证」通知 3 小时内只发一次，不会每 5 分钟刷屏；手动运行不受此限制。
- ck 过期或任务通知提示续期材料失效时，重新打开一次 QQ 音乐金币签到页即可重新抓取。

来源：[qqmusic.snippet](https://github.com/ZenmoFeiShi/Qx/blob/main/docs/qx/qqmusic.snippet) · [qqmusic.js](https://github.com/ZenmoFeiShi/Qx/blob/main/qqmusic.js)
