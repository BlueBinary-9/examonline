<template>
  <div id="app-container">
    <el-container>
      <el-header v-if="isLoggedIn" class="app-header">
        <div class="header-left">
          <span class="logo">在线考试系统</span>
          <el-menu
            :default-active="activeMenu"
            mode="horizontal"
            :ellipsis="false"
            router
            class="header-menu"
          >
            <template v-if="user?.role === 'teacher'">
              <el-menu-item index="/teacher/dashboard">首页</el-menu-item>
              <el-menu-item index="/teacher/questions">题库管理</el-menu-item>
              <el-menu-item index="/teacher/exams">考试管理</el-menu-item>
            </template>
            <template v-else>
              <el-menu-item index="/student/dashboard">考试列表</el-menu-item>
              <el-menu-item index="/student/results">我的成绩</el-menu-item>
            </template>
          </el-menu>
        </div>
        <div class="header-right">
          <span class="user-info">{{ user?.nickname }}（{{ user?.role === 'teacher' ? '教师' : '学生' }}）</span>
          <el-button type="danger" text @click="handleLogout">退出登录</el-button>
        </div>
      </el-header>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute()

const userStr = localStorage.getItem('user')
const user = ref(null)
try { user.value = JSON.parse(userStr) } catch (e) { /* ignore */ }

const isLoggedIn = computed(() => !!user.value)

const activeMenu = computed(() => {
  if (route.path.startsWith('/teacher/questions')) return '/teacher/questions'
  if (route.path.startsWith('/teacher/exams')) return '/teacher/exams'
  if (route.path.startsWith('/student/results')) return '/student/results'
  if (route.path.startsWith('/teacher/dashboard')) return '/teacher/dashboard'
  if (route.path.startsWith('/student')) return '/student/dashboard'
  return route.path
})

function handleLogout() {
  localStorage.removeItem('token')
  localStorage.removeItem('user')
  router.push('/login')
}
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Microsoft YaHei', sans-serif; }
#app-container { min-height: 100vh; background: #f5f7fa; }
.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  padding: 0 24px;
  height: 60px;
}
.header-left { display: flex; align-items: center; gap: 24px; }
.logo { font-size: 18px; font-weight: 700; color: #409eff; white-space: nowrap; }
.header-menu { border-bottom: none !important; }
.header-menu .el-menu-item { height: 60px; line-height: 60px; }
.header-right { display: flex; align-items: center; gap: 12px; }
.user-info { color: #606266; font-size: 14px; }
.el-main { padding: 20px; max-width: 1400px; margin: 0 auto; }
</style>
