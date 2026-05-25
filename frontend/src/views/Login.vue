<template>
  <div class="login-wrapper">
    <el-card class="login-card">
      <h2 class="login-title">在线考试系统</h2>
      <el-form :model="form" :rules="rules" ref="formRef" label-position="top">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="请输入用户名" size="large" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" placeholder="请输入密码" size="large"
            @keyup.enter="handleLogin" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" :loading="loading" @click="handleLogin" style="width:100%">
            登 录
          </el-button>
        </el-form-item>
        <div class="login-tip">
          还没有账号？<router-link to="/register">立即注册</router-link>
        </div>
        <el-divider />
        <div class="test-accounts">
          <p style="color:#909399;font-size:13px;margin-bottom:8px;">测试账号</p>
          <el-space>
            <el-tag type="primary" style="cursor:pointer" @click="quickLogin('teacher1')">教师: teacher1</el-tag>
            <el-tag type="success" style="cursor:pointer" @click="quickLogin('student1')">学生: student1</el-tag>
          </el-space>
        </div>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '../utils/request'

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)
const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

async function handleLogin() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const res = await request({ url: '/api/auth/login', method: 'post', data: form })
    localStorage.setItem('token', res.data.token)
    localStorage.setItem('user', JSON.stringify(res.data.user))
    ElMessage.success('登录成功')
    router.push(res.data.user.role === 'teacher' ? '/teacher/dashboard' : '/student/dashboard')
  } catch (e) { /* handled by interceptor */ }
  finally { loading.value = false }
}

function quickLogin(username) {
  form.username = username
  form.password = '123456'
}
</script>

<style scoped>
.login-wrapper {
  display: flex; justify-content: center; align-items: center;
  min-height: 100vh; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
.login-card { width: 420px; padding: 12px 0; }
.login-title { text-align: center; color: #303133; margin-bottom: 20px; font-size: 22px; }
.login-tip { text-align: center; font-size: 14px; color: #909399; }
.login-tip a { color: #409eff; }
.test-accounts { text-align: center; }
</style>
