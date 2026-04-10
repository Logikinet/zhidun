<template>
  <div class="dashboard-grid">
    <section class="left-column">
      <el-card class="zsd-card auth-card" shadow="never">
        <template #header>
          <div class="card-title">账户与权限</div>
        </template>

        <div v-if="session.isAuthenticated && session.user" class="user-panel">
          <div class="user-name">{{ session.user.username }}</div>
          <div class="user-meta">{{ session.user.email }} · {{ session.user.role }}</div>
          <div class="user-actions">
            <el-button type="primary" @click="refreshReportData" :loading="reportLoading">刷新报告</el-button>
            <el-button @click="logout">退出登录</el-button>
          </div>
        </div>

        <el-tabs v-else class="auth-tabs">
          <el-tab-pane label="登录">
            <el-form :model="loginForm" label-position="top">
              <el-form-item label="用户名或邮箱">
                <el-input v-model="loginForm.username_or_email" placeholder="请输入用户名或邮箱" />
              </el-form-item>
              <el-form-item label="密码">
                <el-input v-model="loginForm.password" type="password" show-password placeholder="请输入密码" />
              </el-form-item>
              <el-button type="primary" class="full-btn" :loading="authLoading" @click="handleLogin">登录</el-button>
            </el-form>
          </el-tab-pane>
          <el-tab-pane label="注册">
            <el-form :model="registerForm" label-position="top">
              <el-form-item label="用户名">
                <el-input v-model="registerForm.username" placeholder="3-64 位" />
              </el-form-item>
              <el-form-item label="邮箱">
                <el-input v-model="registerForm.email" placeholder="请输入邮箱" />
              </el-form-item>
              <el-form-item label="密码">
                <el-input v-model="registerForm.password" type="password" show-password placeholder="至少 6 位" />
              </el-form-item>
              <el-button type="primary" class="full-btn" :loading="authLoading" @click="handleRegister">注册</el-button>
            </el-form>
          </el-tab-pane>
        </el-tabs>
      </el-card>

      <el-card class="zsd-card stats-card" shadow="never">
        <template #header>
          <div class="card-title">风险统计</div>
        </template>
        <div class="stats-grid">
          <div class="stat-item">
            <span>总报告</span>
            <strong>{{ reportSummary.total_reports }}</strong>
          </div>
          <div class="stat-item high">
            <span>高风险</span>
            <strong>{{ reportSummary.high_risk_reports }}</strong>
          </div>
          <div class="stat-item medium">
            <span>中风险</span>
            <strong>{{ reportSummary.medium_risk_reports }}</strong>
          </div>
          <div class="stat-item low">
            <span>低风险</span>
            <strong>{{ reportSummary.low_risk_reports }}</strong>
          </div>
        </div>
        <RiskDonutChart
          :high="reportSummary.high_risk_reports"
          :medium="reportSummary.medium_risk_reports"
          :low="reportSummary.low_risk_reports"
        />
      </el-card>
    </section>

    <section class="right-column">
      <el-card class="zsd-card scan-card" shadow="never">
        <template #header>
          <div class="card-title">内容检测</div>
        </template>

        <el-tabs>
          <el-tab-pane label="文本检测">
            <el-form :model="textScanForm" label-position="top">
              <el-form-item label="待检测文本">
                <el-input
                  v-model="textScanForm.text"
                  type="textarea"
                  :rows="8"
                  placeholder="粘贴文档内容，系统会执行规则检测 + 语义分析 + 自动脱敏"
                />
              </el-form-item>
              <div class="scan-options">
                <el-switch v-model="textScanForm.do_masking" active-text="开启脱敏" />
                <el-switch v-model="textScanForm.save_report" active-text="保存报告" />
              </div>
              <el-button type="primary" :loading="scanLoading" @click="runTextScan">开始文本检测</el-button>
            </el-form>
          </el-tab-pane>

          <el-tab-pane label="文件检测">
            <div class="file-picker-row">
              <input type="file" @change="onFileChange" />
              <span class="file-name">{{ selectedFile ? selectedFile.name : "未选择文件" }}</span>
            </div>
            <p class="file-tip">支持 PDF / DOCX / XLSX / TXT</p>
            <div class="scan-options">
              <el-switch v-model="fileScanForm.do_masking" active-text="开启脱敏" />
              <el-switch v-model="fileScanForm.save_report" active-text="保存报告" />
            </div>
            <el-button type="primary" :loading="scanLoading" @click="runFileScan">上传并检测</el-button>
          </el-tab-pane>
        </el-tabs>
      </el-card>

      <el-card v-if="latestResult" class="zsd-card result-card" shadow="never">
        <template #header>
          <div class="result-head">
            <div class="card-title">检测结果</div>
            <div class="result-tags">
              <el-tag :type="riskTagType(latestResult.overall_risk)" effect="dark">
                {{ latestResult.overall_risk.toUpperCase() }}
              </el-tag>
              <el-tag v-if="latestResult.report_id" type="info">报告 #{{ latestResult.report_id }}</el-tag>
            </div>
          </div>
        </template>

        <p class="summary">{{ latestResult.summary }}</p>

        <el-descriptions :column="2" border>
          <el-descriptions-item label="规则命中">{{ latestResult.statistics.rule_hit_count || 0 }}</el-descriptions-item>
          <el-descriptions-item label="语义评分">{{ latestResult.statistics.semantic_score || 0 }}</el-descriptions-item>
          <el-descriptions-item label="高风险命中">
            {{ latestResult.statistics.by_severity?.high || 0 }}
          </el-descriptions-item>
          <el-descriptions-item label="脱敏替换">
            {{ latestResult.statistics.masked_replacements || 0 }}
          </el-descriptions-item>
        </el-descriptions>

        <el-table :data="latestResult.rule_hits" size="small" style="margin-top: 14px" max-height="220">
          <el-table-column prop="rule_name" label="规则" min-width="120" />
          <el-table-column prop="severity" label="等级" min-width="80" />
          <el-table-column prop="match_text" label="命中内容" min-width="200" show-overflow-tooltip />
        </el-table>

        <div class="preview-wrap">
          <div>
            <h4>原文预览</h4>
            <pre>{{ latestResult.original_preview }}</pre>
          </div>
          <div>
            <h4>脱敏预览</h4>
            <pre>{{ latestResult.masked_preview }}</pre>
          </div>
        </div>
      </el-card>

      <el-card class="zsd-card history-card" shadow="never">
        <template #header>
          <div class="history-head">
            <div class="card-title">报告历史</div>
            <el-input-number v-model="queryReportId" :min="1" controls-position="right" />
            <el-button @click="loadReportDetail">按 ID 查询</el-button>
          </div>
        </template>

        <el-table :data="reportList" size="small" max-height="240" @row-click="onReportRowClick">
          <el-table-column prop="id" label="ID" width="70" />
          <el-table-column prop="source_type" label="来源" width="90" />
          <el-table-column prop="overall_risk" label="风险" width="90" />
          <el-table-column prop="summary" label="摘要" min-width="260" show-overflow-tooltip />
          <el-table-column prop="created_at" label="时间" min-width="165">
            <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
          </el-table-column>
        </el-table>

        <div v-if="selectedReportDetail" class="detail-box">
          <h4>报告 #{{ selectedReportDetail.id }}</h4>
          <p>{{ selectedReportDetail.summary }}</p>
        </div>
      </el-card>
    </section>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, onMounted } from "vue";
import { ElMessage } from "element-plus";
import { login, register } from "@/api/auth";
import { fetchReportById, fetchReportList, fetchReportSummary } from "@/api/reports";
import { scanFile, scanText, type ScanReport } from "@/api/scan";
import RiskDonutChart from "@/components/RiskDonutChart.vue";
import { useSessionStore } from "@/stores/session";

const session = useSessionStore();

const authLoading = ref(false);
const scanLoading = ref(false);
const reportLoading = ref(false);

const loginForm = reactive({
  username_or_email: "",
  password: "",
});

const registerForm = reactive({
  username: "",
  email: "",
  password: "",
});

const textScanForm = reactive({
  text: "",
  do_masking: true,
  save_report: true,
});

const fileScanForm = reactive({
  do_masking: true,
  save_report: true,
});

const latestResult = ref<ScanReport | null>(null);
const selectedFile = ref<File | null>(null);

const reportSummary = reactive({
  total_reports: 0,
  high_risk_reports: 0,
  medium_risk_reports: 0,
  low_risk_reports: 0,
  latest_report_at: "",
});
const reportList = ref<any[]>([]);
const selectedReportDetail = ref<any | null>(null);
const queryReportId = ref<number>(1);

function riskTagType(level: string) {
  if (level === "high") return "danger";
  if (level === "medium") return "warning";
  return "success";
}

function formatTime(value: string) {
  if (!value) return "-";
  return new Date(value).toLocaleString();
}

async function handleLogin() {
  if (!loginForm.username_or_email || !loginForm.password) {
    ElMessage.warning("请填写账号和密码");
    return;
  }
  authLoading.value = true;
  try {
    const data = await login(loginForm);
    session.setSession(data.access_token, data.user);
    ElMessage.success("登录成功");
    await refreshReportData();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || "登录失败");
  } finally {
    authLoading.value = false;
  }
}

async function handleRegister() {
  if (!registerForm.username || !registerForm.email || !registerForm.password) {
    ElMessage.warning("请完整填写注册信息");
    return;
  }
  authLoading.value = true;
  try {
    await register(registerForm);
    ElMessage.success("注册成功，请登录");
    loginForm.username_or_email = registerForm.username;
    registerForm.password = "";
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || "注册失败");
  } finally {
    authLoading.value = false;
  }
}

function logout() {
  session.clearSession();
  reportList.value = [];
  selectedReportDetail.value = null;
  reportSummary.total_reports = 0;
  reportSummary.high_risk_reports = 0;
  reportSummary.medium_risk_reports = 0;
  reportSummary.low_risk_reports = 0;
  ElMessage.info("已退出");
}

async function runTextScan() {
  if (!textScanForm.text.trim()) {
    ElMessage.warning("请输入要检测的文本");
    return;
  }
  scanLoading.value = true;
  try {
    const payload = {
      ...textScanForm,
      save_report: session.isAuthenticated ? textScanForm.save_report : false,
    };
    if (textScanForm.save_report && !session.isAuthenticated) {
      ElMessage.info("未登录状态下仅做检测，不保存报告");
    }
    const result = await scanText(payload);
    latestResult.value = result;
    if (result.report_id) {
      queryReportId.value = result.report_id;
    }
    ElMessage.success("文本检测完成");
    await refreshReportData();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || "文本检测失败");
  } finally {
    scanLoading.value = false;
  }
}

function onFileChange(event: Event) {
  const target = event.target as HTMLInputElement;
  const file = target.files?.[0] || null;
  selectedFile.value = file;
}

async function runFileScan() {
  if (!selectedFile.value) {
    ElMessage.warning("请先选择文件");
    return;
  }
  scanLoading.value = true;
  try {
    const shouldSave = session.isAuthenticated ? fileScanForm.save_report : false;
    if (fileScanForm.save_report && !session.isAuthenticated) {
      ElMessage.info("未登录状态下仅做检测，不保存报告");
    }
    const formData = new FormData();
    formData.append("file", selectedFile.value);
    formData.append("do_masking", String(fileScanForm.do_masking));
    formData.append("save_report", String(shouldSave));
    const result = await scanFile(formData);
    latestResult.value = result;
    if (result.report_id) {
      queryReportId.value = result.report_id;
    }
    ElMessage.success("文件检测完成");
    await refreshReportData();
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || "文件检测失败");
  } finally {
    scanLoading.value = false;
  }
}

async function refreshReportData() {
  if (!session.isAuthenticated) {
    return;
  }
  reportLoading.value = true;
  try {
    const [summary, list] = await Promise.all([fetchReportSummary(), fetchReportList(30, 0)]);
    reportSummary.total_reports = summary.total_reports || 0;
    reportSummary.high_risk_reports = summary.high_risk_reports || 0;
    reportSummary.medium_risk_reports = summary.medium_risk_reports || 0;
    reportSummary.low_risk_reports = summary.low_risk_reports || 0;
    reportSummary.latest_report_at = summary.latest_report_at || "";
    reportList.value = list;
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || "获取报告数据失败");
  } finally {
    reportLoading.value = false;
  }
}

async function loadReportDetail() {
  if (!session.isAuthenticated) {
    ElMessage.warning("请先登录");
    return;
  }
  if (!queryReportId.value) {
    return;
  }
  try {
    selectedReportDetail.value = await fetchReportById(queryReportId.value);
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || "获取报告详情失败");
  }
}

function onReportRowClick(row: any) {
  queryReportId.value = row.id;
  selectedReportDetail.value = row;
}

onMounted(async () => {
  if (session.isAuthenticated) {
    try {
      await session.refreshMe();
    } catch {
      session.clearSession();
    }
  }
  await refreshReportData();
});
</script>

<style scoped>
.dashboard-grid {
  display: grid;
  grid-template-columns: 320px 1fr;
  gap: 14px;
}

.left-column,
.right-column {
  display: grid;
  gap: 14px;
  align-content: start;
}

.card-title {
  font-size: 15px;
  font-weight: 700;
  color: #0f172a;
}

.auth-card :deep(.el-card__header),
.stats-card :deep(.el-card__header),
.scan-card :deep(.el-card__header),
.result-card :deep(.el-card__header),
.history-card :deep(.el-card__header) {
  border-bottom: 1px solid #eef2f7;
}

.user-panel {
  display: grid;
  gap: 8px;
}

.user-name {
  font-size: 20px;
  font-weight: 700;
}

.user-meta {
  color: #64748b;
  font-size: 13px;
  word-break: break-all;
}

.user-actions {
  display: flex;
  gap: 10px;
  margin-top: 6px;
}

.full-btn {
  width: 100%;
}

.stats-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.stat-item {
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 10px;
  display: grid;
  gap: 4px;
}

.stat-item span {
  color: #64748b;
  font-size: 12px;
}

.stat-item strong {
  font-size: 24px;
}

.stat-item.high strong {
  color: #dc2626;
}

.stat-item.medium strong {
  color: #d97706;
}

.stat-item.low strong {
  color: #059669;
}

.scan-options {
  display: flex;
  gap: 16px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.file-picker-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.file-name {
  color: #475569;
  font-size: 13px;
}

.file-tip {
  margin: 8px 0 10px;
  color: #64748b;
  font-size: 12px;
}

.result-head,
.history-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.result-tags {
  display: flex;
  gap: 8px;
}

.summary {
  margin-top: 0;
  color: #334155;
}

.preview-wrap {
  margin-top: 14px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.preview-wrap h4 {
  margin: 0 0 8px;
  font-size: 13px;
  color: #334155;
}

.preview-wrap pre {
  margin: 0;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  border-radius: 10px;
  padding: 10px;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 220px;
  overflow: auto;
  font-size: 12px;
  line-height: 1.45;
}

.detail-box {
  margin-top: 12px;
  border-top: 1px solid #e2e8f0;
  padding-top: 10px;
}

.detail-box h4 {
  margin: 0 0 6px;
}

.detail-box p {
  margin: 0;
  color: #334155;
}

@media (max-width: 980px) {
  .dashboard-grid {
    grid-template-columns: 1fr;
  }

  .preview-wrap {
    grid-template-columns: 1fr;
  }
}
</style>
