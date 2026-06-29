<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <h3>通知通道</h3>
      <el-button type="primary" @click="showCreate=true">添加通道</el-button>
    </div>
    <el-card>
      <el-empty v-if="channels.length===0" description="暂未配置通知通道" />
      <el-table v-else :data="channels" style="width:100%">
        <el-table-column label="类型" width="160">
          <template #default="{ row }">{{ typeLabel(row.type) }}</template>
        </el-table-column>
        <el-table-column label="配置摘要">
          <template #default="{ row }">
            <span v-if="row.type==='wecom'">CorpID: {{ row.config?.corpid || '***' }}, AgentID: {{ row.config?.agentid || '***' }}</span>
            <span v-else-if="row.type==='dingtalk'">{{ row.config?.name || '钉钉机器人' }}</span>
            <span v-else-if="row.type==='wecom_bot'">{{ row.config?.name || '企业微信机器人' }}</span>
            <span v-else-if="row.type==='email'">{{ row.config?.email_to || '***' }}</span>
            <span v-else-if="row.type==='bark'">{{ (row.config?.bark_url || '***').replace(/\/\/.*@/, '//***@') }}</span>
            <span v-else-if="row.type==='pushplus'">Token: {{ row.config?.token || '***' }}</span>
            <span v-else>已配置</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-switch v-model="row.is_enabled" @change="toggleChannel(row)" />
          </template>
        </el-table-column>
        <el-table-column label="验证" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_verified ? 'success' : 'warning'" size="small">
              {{ row.is_verified ? '已验证' : '未验证' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button link type="primary" @click="verifyChannel(row)">验证</el-button>
            <el-button link type="danger" @click="delChannel(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="showCreate" title="添加通知通道" :width="dialogWidth">
      <el-form :model="createForm" ref="createRef">
        <el-form-item label="通道类型" prop="type">
          <el-select v-model="createForm.type" style="width:100%" @change="onTypeChange">
            <el-option label="企业微信应用" value="wecom" />
            <el-option label="企业微信机器人" value="wecom_bot" />
            <el-option label="钉钉机器人" value="dingtalk" />
            <el-option label="邮件" value="email" />
            <el-option label="Bark" value="bark" />
            <el-option label="PushPlus" value="pushplus" />
          </el-select>
        </el-form-item>

        <template v-if="createForm.type==='wecom'">
          <el-form-item label="企业ID (CorpID)" prop="corpid">
            <el-input v-model="createForm.corpid" placeholder="企业微信 CorpID" />
          </el-form-item>
          <el-form-item label="应用Secret" prop="secret">
            <el-input v-model="createForm.secret" type="password" show-password placeholder="应用 Secret" />
          </el-form-item>
          <el-form-item label="应用AgentID" prop="agentid">
            <el-input v-model="createForm.agentid" placeholder="应用 AgentID" />
          </el-form-item>
        </template>

        <template v-if="createForm.type==='dingtalk'">
          <el-form-item label="通道名称" prop="dingtalk_name">
            <el-input v-model="createForm.dingtalk_name" placeholder="例如：项目通知群" />
          </el-form-item>
          <el-form-item label="Webhook地址" prop="dingtalk_webhook">
            <el-input v-model="createForm.dingtalk_webhook" placeholder="https://oapi.dingtalk.com/robot/send?access_token=..." />
          </el-form-item>
          <el-form-item label="加签密钥(可选)">
            <el-input v-model="createForm.dingtalk_secret" type="password" show-password placeholder="机器人安全设置中的加签密钥" />
          </el-form-item>
        </template>

        <template v-if="createForm.type==='wecom_bot'">
          <el-form-item label="通道名称" prop="wecom_bot_name">
            <el-input v-model="createForm.wecom_bot_name" placeholder="例如：团队通知机器人" />
          </el-form-item>
          <el-form-item label="Webhook地址" prop="wecom_bot_webhook">
            <el-input v-model="createForm.wecom_bot_webhook" placeholder="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=..." />
          </el-form-item>
        </template>

        <template v-if="createForm.type==='email'">
          <el-form-item label="发件人邮箱">
            <el-input v-model="createForm.email_from" placeholder="your@example.com" />
          </el-form-item>
          <el-form-item label="收件人邮箱">
            <el-input v-model="createForm.email_to" placeholder="target@example.com" />
          </el-form-item>
          <el-form-item label="邮箱授权码">
            <el-input v-model="createForm.email_auth_code" type="password" show-password placeholder="邮箱 SMTP 授权码" />
          </el-form-item>
          <el-form-item label="SMTP服务器">
            <el-input v-model="createForm.smtp_host" placeholder="smtp.qq.com" />
          </el-form-item>
          <el-form-item label="SMTP端口">
            <el-input-number v-model="createForm.smtp_port" :min="1" :max="65535" />
          </el-form-item>
        </template>

        <template v-if="createForm.type==='bark'">
          <el-form-item label="Bark链接">
            <el-input v-model="createForm.bark_url" placeholder="https://api.day.app/your_device_key" />
          </el-form-item>
        </template>

        <template v-if="createForm.type==='pushplus'">
          <el-form-item label="PushPlus Token" prop="pushplus_token">
            <el-input v-model="createForm.pushplus_token" type="password" show-password placeholder="在 pushplus.plus 获取个人 Token" />
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="showCreate=false">取消</el-button>
        <el-button type="primary" @click="handleCreate" :loading="creating">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { channelApi } from '../../api'

const channels = ref<any[]>([])
const showCreate = ref(false)
const creating = ref(false)
const createRef = ref()
const createForm = ref({
  type: 'wecom' as string,
  corpid: '', secret: '', agentid: '',
  dingtalk_name: '', dingtalk_webhook: '', dingtalk_secret: '',
  wecom_bot_name: '', wecom_bot_webhook: '',
  smtp_host: 'smtp.qq.com', smtp_port: 587, email_from: '', email_to: '', email_auth_code: '',
  bark_url: 'https://api.day.app/',
  pushplus_token: '',
})

const typeLabels: Record<string, string> = {
  wecom: '企业微信应用',
  wecom_bot: '企业微信机器人',
  dingtalk: '钉钉机器人',
  email: '邮件',
  bark: 'Bark',
  pushplus: 'PushPlus',
}

function typeLabel(type: string) {
  return typeLabels[type] || type
}

function onTypeChange() {
  // reset validation when type changes
  createRef.value?.clearValidate()
}

async function load() {
  try { channels.value = (await channelApi.list()).data.items } catch {}
}

async function toggleChannel(channel: any) {
  try {
    await channelApi.update(channel.id, { is_enabled: channel.is_enabled })
    ElMessage.success('更新成功')
  } catch { channel.is_enabled = !channel.is_enabled }
}

async function verifyChannel(channel: any) {
  try {
    const res = await channelApi.verify(channel.id)
    ElMessage.success(res.data.message)
    load()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '验证失败')
  }
}

async function delChannel(channel: any) {
  try {
    await ElMessageBox.confirm('确定删除该通知通道？', '确认', { type: 'warning' })
    await channelApi.delete(channel.id)
    ElMessage.success('已删除')
    load()
  } catch {}
}

async function handleCreate() {
  const config: any = {}
  if (createForm.value.type === 'wecom') {
    config.corpid = createForm.value.corpid
    config.secret = createForm.value.secret
    config.agentid = createForm.value.agentid
  } else if (createForm.value.type === 'dingtalk') {
    config.name = createForm.value.dingtalk_name
    config.webhook = createForm.value.dingtalk_webhook
    config.secret = createForm.value.dingtalk_secret
  } else if (createForm.value.type === 'wecom_bot') {
    config.name = createForm.value.wecom_bot_name
    config.webhook = createForm.value.wecom_bot_webhook
  } else if (createForm.value.type === 'email') {
    config.smtp_host = createForm.value.smtp_host
    config.smtp_port = createForm.value.smtp_port
    config.email_from = createForm.value.email_from
    config.email_to = createForm.value.email_to
    config.email_auth_code = createForm.value.email_auth_code
  } else if (createForm.value.type === 'bark') {
    config.bark_url = createForm.value.bark_url
  } else if (createForm.value.type === 'pushplus') {
    config.token = createForm.value.pushplus_token
  }
  creating.value = true
  try {
    await channelApi.create({ type: createForm.value.type, config })
    ElMessage.success('通道创建成功')
    showCreate.value = false
    load()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail?.message || '创建失败')
  } finally { creating.value = false }
}

onMounted(load)
onMounted(() => window.addEventListener('resize', onResize))
onUnmounted(() => window.removeEventListener('resize', onResize))

const windowWidth = ref(window.innerWidth)
function onResize() { windowWidth.value = window.innerWidth }
const dialogWidth = computed(() => windowWidth.value < 768 ? '95%' : '500px')
</script>
