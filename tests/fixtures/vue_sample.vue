<template>
  <!-- vue-001: v-if 和 v-for 同时使用 -->
  <div class="user-list">
    <div v-for="user in users" v-if="isActive" :key="user.id" class="user-card">
      {{ user.name }}
    </div>

    <!-- vue-003: 缺少 key 属性 -->
    <div v-for="item in items" class="item">
      {{ item.name }}
    </div>

    <!-- vue-006: 模板中复杂表达式 -->
    <div>
      {{ items.filter(i => i.active && i.price > 100 ? i.name + ' - ' + i.price : '').join(', ') }}
    </div>

    <!-- vue-010: v-html 安全风险 -->
    <div v-html="userInput"></div>

    <!-- vue-008: props 缺少类型验证 -->
    <child-component :title="pageTitle" :count="itemCount" />
  </div>
</template>

<script>
// vue-007: 未使用的组件导入
import { ref, computed, watch, onMounted } from 'vue'
import ChildComponent from './ChildComponent.vue'
import UnusedComponent from './UnusedComponent.vue'

export default {
  name: 'userlist',  // vue-002: 组件命名不规范
  props: {
    title: String,
    count: Number,
  },
  data() {
    return {
      users: [],
      items: [],
      isActive: true,
      userInput: '<script>alert("xss")</script>',
    }
  },
  // vue-005: watch 缺少配置
  watch: {
    users(newVal) {
      console.log('Users changed:', newVal)
    }
  },
  // vue-011: 生命周期钩子使用不当
  created() {
    document.querySelector('.app').addEventListener('click', this.handleClick)
  },
  mounted() {
    // vue-009: 直接修改 props
    this.title = 'New Title'
  }
}
</script>
