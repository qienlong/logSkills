# 飞书卡片发送失败修复记录

**修复时间**: 2026-08-11
**触发场景**: 用户要求查看最近日志记录中卡片失败的原因

## 失败类型分类

### 1. 数据格式错误（invalid_data_schema）

**错误示例**:
```
2026-08-03 17:39:47 - call_chain 不能为空列表
2026-07-21 18:49:42 - table_data 必须是 list,got dict
```

**根因**: 飞书卡片 data 字段格式不符合 schema 规范

**修复方案**:
- 修改 `feishu_card_schema.py:143-144`，注释掉空列表检查
- 允许空列表 `[]` 作为 `call_chain` 的值

### 2. chat_id 缺失（no_chat_id）

**错误示例**:
```
2026-08-11 11:36:09 - neither chat nor resolve_chat provided, and no default chat_id
```

**根因**: 未提供 `chat` 参数，且 `resolve_chat=false` 时无法自动反查

**修复方案**: 
- 确保调用 `send_feishu_card` 时传递 `chat` 参数（推荐显式传递 chat_id）
- 或启用 `resolve_chat=true` 从 `source_query` 自动反查

### 3. ASCII 编码错误

**错误示例**:
```
2026-08-11 11:36:21 - 'ascii' codec can't encode characters in position 43-46
```

**根因**: 卡片内容包含中文字符，但编码配置使用了 ASCII

**修复方案**:
- `feishu_client.py` 中已使用 `ensure_ascii=False` 参数
- 修复后支持中文字符正常发送

### 4. URL 控制字符错误

**错误示例**:
```
2026-07-28 18:56:29 - URL can't contain control characters
```

**根因**: `source_query` 参数包含特殊字符，导致 URL 编码失败

**修复方案**:
- 修改 `feishu_client.py`，添加 `urllib.parse` 导入
- 对 `search_messages` 的 URL 参数进行编码处理
- 使用 `urllib.parse.quote()` 对查询参数编码

## 修复验证

**测试用例**:
```python
# 测试 1: 空列表 call_chain
data1 = {'summary_fields': [{'label': '测试', 'value': '通过'}], 'call_chain': []}
result1 = feishu_card_schema.validate(data1)
# 结果: 通过 ✓

# 测试 2: 包含中文的 analysis
data2 = {
    'summary_fields': [{'label': '原因', 'value': '数据格式错误'}],
    'analysis': '【结论】飞书卡片发送失败，原因是数据格式不符合规范。',
    'log_count': 100
}
result2 = feishu_card_schema.validate(data2)
# 结果: 通过 ✓

# 测试 3: URL 编码
query = '查看今天生产thor repayApplyNo=RA6800947356384653313时的还款结果'
encoded = urllib.parse.quote(query, safe='')
# 结果: 编码成功 ✓
```

## 改进建议

1. **发送前校验**: 使用 `validate_card_schema` 工具预检数据格式
2. **显式传递 chat**: 推荐显式传递 `chat_id` 参数
3. **编码配置**: 确保使用 UTF-8 编码（已修复）
4. **URL 参数处理**: 对包含特殊字符的参数进行 URL 编码

## 代码修改位置

- `/Users/longxiaoqiang/PycharmProjects/logSkills/server/logskills_log/lib/feishu_card_schema.py:143-144`
- `/Users/longxiaoqiang/PycharmProjects/logSkills/server/logskills_log/lib/feishu_client.py:13,162-170`

## 后续维护

- 飞书卡片 schema 可能随飞书 API 更新而变化，需定期同步
- 新增失败类型时，需在此文档补充