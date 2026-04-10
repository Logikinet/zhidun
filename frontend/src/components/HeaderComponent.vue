<template>
  <header class="header-shell">
    <div class="brand-wrap">
      <div class="brand-mark">Z</div>
      <div>
        <h1>智审盾</h1>
        <p>网络敏感信息智能审核 MVP</p>
      </div>
    </div>
  </header>
</template>

<script setup></script>

<style scoped>
.header-shell {
  background: linear-gradient(110deg, #0f766e 0%, #0e7490 55%, #1d4ed8 100%);
  min-height: 92px;
  padding: 20px 24px;
  color: #fff;
  box-shadow: 0 8px 26px rgba(15, 118, 110, 0.25);
}

.brand-wrap {
  display: flex;
  align-items: center;
  gap: 14px;
}

.brand-mark {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  font-weight: 700;
  background: rgba(255, 255, 255, 0.2);
  backdrop-filter: blur(4px);
}

h1 {
  margin: 0;
  font-size: 24px;
  line-height: 1.1;
}

p {
  margin: 4px 0 0;
  font-size: 13px;
  opacity: 0.95;
}
</style>
