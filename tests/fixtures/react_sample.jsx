import React, { useState, useEffect } from 'react';

// 这是一个有多个问题的 React 组件示例
// 用于测试 CodeLens-AI 的诊断规则

function userProfile({ userId }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filter, setFilter] = useState('');
  const [sortBy, setSortBy] = useState('name');
  const [page, setPage] = useState(1);

  // react-001: useEffect 缺少依赖项
  useEffect(() => {
    async function fetchData() {
      try {
        const response = await fetch(`/api/users/${userId}`);
        const result = await response.json();
        setData(result);
        setLoading(false);
      } catch (err) {
        console.error('Failed to fetch user:', err);
        setError(err.message);
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  // react-004: 内联函数定义
  const handleClick = () => {
    setPage(page + 1);
  };

  // react-002: 渲染中直接调用 setter
  if (loading) {
    setLoading(false);
  }

  return (
    <div className="container">
      <div className="header">
        <h1>User Profile</h1>
        <div className="actions">
          <button onClick={() => setPage(1)}>Reset</button>
          <button onClick={() => setFilter('')}>Clear Filter</button>
        </div>
      </div>

      {/* react-003: 缺少 key 属性 */}
      <div className="content">
        {data && data.posts && data.posts.map(post => (
          <div className="post-card">
            <h2>{post.title}</h2>
            <p>{post.excerpt}</p>
          </div>
        ))}

        {/* react-006: dangerouslySetInnerHTML */}
        <div dangerouslySetInnerHTML={{ __html: data.bio }} />

        {/* react-012: && 条件渲染 */}
        {data.posts.length && <span>Has posts</span>}
      </div>

      {/* react-010: 过度 div 嵌套 */}
      <div>
        <div>
          <div>
            <div>
              <div>
                <div>
                  <span>Deeply nested</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default userProfile;
