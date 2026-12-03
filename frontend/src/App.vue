<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <el-container class="layout">
    <el-header class="header">
      <div class="brand">UseCase Pilot</div>
      <nav>
        <RouterLink to="/">首页</RouterLink>
        <RouterLink to="/stories">用户故事</RouterLink>
      </nav>
    </el-header>
    <el-main>
      <RouterView />
    </el-main>
    <el-footer class="footer">
      深圳技术大学《软件工程》课程项目 · 2026
    </el-footer>
  </el-container>
</template>

<style>
body { margin: 0; font-family: 'Helvetica Neue', Arial, 'PingFang SC', 'Microsoft YaHei', sans-serif; }
.header { display: flex; align-items: center; gap: 32px; border-bottom: 1px solid #e4e7ed; }
.brand { font-weight: 700; font-size: 18px; }
.header nav a { margin-right: 16px; color: #409eff; text-decoration: none; }
.footer { text-align: center; color: #909399; font-size: 12px; }
.layout { min-height: 100vh; }
</style>
