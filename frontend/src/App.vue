<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <el-container class="layout">
    <el-header class="header">
      <RouterLink class="brand" to="/">
        <span class="brand-mark">UP</span>
        <span>UseCase Pilot</span>
      </RouterLink>
      <nav>
        <RouterLink to="/">首页</RouterLink>
        <RouterLink to="/projects">项目管理</RouterLink>
      </nav>
    </el-header>
    <el-main class="main">
      <RouterView />
    </el-main>
    <el-footer class="footer">
      深圳技术大学《软件工程》课程项目 · 2026
    </el-footer>
  </el-container>
</template>

<style>
:root {
  color: #1d2939;
  background: #f5f7fb;
  font-family: Inter, 'PingFang SC', 'Microsoft YaHei', sans-serif;
}
* { box-sizing: border-box; }
body { margin: 0; min-width: 320px; background: #f5f7fb; }
.layout { min-height: 100vh; }
.header {
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #e6eaf0;
  background: rgba(255, 255, 255, .95);
  backdrop-filter: blur(12px);
}
.brand { display: flex; align-items: center; gap: 10px; color: #17233d; font-size: 18px; font-weight: 750; text-decoration: none; }
.brand-mark { display: grid; width: 34px; height: 34px; place-items: center; border-radius: 10px; color: white; background: linear-gradient(135deg, #4f7cff, #6c4de6); font-size: 13px; }
.header nav { display: flex; gap: 8px; }
.header nav a { padding: 8px 13px; border-radius: 8px; color: #52606d; text-decoration: none; }
.header nav a.router-link-exact-active { color: #315efb; background: #edf2ff; font-weight: 600; }
.main { width: min(1220px, 100%); margin: 0 auto; padding: 28px 24px 40px; }
.footer { text-align: center; color: #98a2b3; font-size: 12px; }
.page-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 22px; }
.page-heading h1 { margin: 0 0 7px; color: #101828; font-size: 27px; }
.page-heading p { margin: 0; color: #667085; line-height: 1.7; }
.panel { border: 1px solid #e9edf3; border-radius: 14px; background: #fff; box-shadow: 0 8px 24px rgba(16, 24, 40, .04); }
.muted { color: #98a2b3; }
.empty-state { padding: 44px 16px; text-align: center; }
.stat-grid { display: grid; grid-template-columns: repeat(5, minmax(110px, 1fr)); gap: 12px; margin-bottom: 18px; }
.stat-card { padding: 17px; border: 1px solid #e9edf3; border-radius: 12px; background: #fff; }
.stat-card .value { color: #17233d; font-size: 26px; font-weight: 750; }
.stat-card .label { margin-top: 4px; color: #7a8699; font-size: 13px; }
@media (max-width: 720px) {
  .header { padding: 0 14px; }
  .main { padding: 20px 14px 32px; }
  .page-heading { flex-direction: column; }
  .stat-grid { grid-template-columns: repeat(2, 1fr); }
  .brand > span:last-child { display: none; }
}
</style>
