// 账户信息页面JavaScript

let currentAccount = "";

// 页面加载时获取账户列表
document.addEventListener("DOMContentLoaded", function () {
  loadTradingAccounts();
  loadAccounts();
});

// 加载富途交易账户列表
async function loadTradingAccounts() {
  try {
    const data = await apiRequest("/api/trading-accounts");

    if (data.success && data.data) {
      displayTradingAccounts(data.data);
    } else {
      showError("tradingAccountsTable", `加载交易账户失败: ${data.error}`);
    }
  } catch (error) {
    handleApiError(error, "tradingAccountsTable");
  }
}

// 显示交易账户列表
function displayTradingAccounts(accounts) {
  if (!accounts.length) {
    document.getElementById("tradingAccountsTable").innerHTML =
      '<div style="padding: 20px; text-align: center; color: #666;">暂无交易账户</div>';
    return;
  }

  let tableHTML = `
        <table>
            <thead>
                <tr>
                    <th>账户ID</th>
                    <th>交易环境</th>
                    <th>账户类型</th>
                    <th>综合账户卡号</th>
                    <th>业务账户卡号</th>
                    <th>所属券商</th>
                    <th>模拟账户类型</th>
                    <th>交易市场权限</th>
                    <th>账户状态</th>
                </tr>
            </thead>
            <tbody>
    `;

  accounts.forEach((account) => {
    const envClass =
      account.trd_env_raw === "REAL" ? "price-positive" : "price-negative";
    const statusClass =
      account.acc_status === "ACTIVE" ? "status-filled" : "status-cancelled";

    tableHTML += `
            <tr>
                <td class="option-code">${account.acc_id}</td>
                <td><span class="${envClass}">${account.trd_env}</span></td>
                <td>${account.acc_type}</td>
                <td>${account.uni_card_num}</td>
                <td>${account.card_num}</td>
                <td>${account.security_firm}</td>
                <td>${account.sim_acc_type}</td>
                <td>
                    ${account.trdmarket_auth
                      .map(
                        (market) =>
                          `<span class="status-badge" style="margin: 2px;">${market}</span>`
                      )
                      .join("")}
                </td>
                <td><span class="status-badge ${statusClass}">${
      account.acc_status
    }</span></td>
            </tr>
        `;
  });

  tableHTML += "</tbody></table>";
  document.getElementById("tradingAccountsTable").innerHTML = tableHTML;
}

// 加载账户列表
async function loadAccounts() {
  try {
    const data = await apiRequest("/api/accounts");

    const select = document.getElementById("accountSelect");
    select.innerHTML = '<option value="">选择账户...</option>';

    if (data.success && data.data) {
      data.data.forEach((account) => {
        const option = document.createElement("option");
        option.value = account.name;
        option.textContent = `${account.name} (${account.description})`;
        select.appendChild(option);
      });
    }
  } catch (error) {
    console.error("加载账户列表失败:", error);
  }
}

// 账户选择变化
document
  .getElementById("accountSelect")
  .addEventListener("change", function () {
    currentAccount = this.value;
    if (currentAccount) {
      document.getElementById("accountInfo").style.display = "block";
      loadAccountBasicInfo();
      loadAccountData();
    } else {
      document.getElementById("accountInfo").style.display = "none";
    }
  });

// 加载账户基本信息
async function loadAccountBasicInfo() {
  if (!currentAccount) return;

  try {
    // 从配置账户列表中获取基本信息
    const configData = await apiRequest("/api/accounts");

    if (configData.success && configData.data) {
      const configAccount = configData.data.find(
        (acc) => acc.name === currentAccount
      );

      if (configAccount) {
        // 同时获取富途交易账户信息
        let tradingAccountInfo = null;
        try {
          const tradingData = await apiRequest("/api/trading-accounts");
          if (tradingData.success && tradingData.data) {
            // 如果配置中有真实的账户ID，尝试匹配
            if (
              configAccount.futu_config &&
              configAccount.futu_config.account_id &&
              configAccount.futu_config.account_id !== "demo_account_id"
            ) {
              tradingAccountInfo = tradingData.data.find(
                (acc) => acc.acc_id === configAccount.futu_config.account_id
              );
            }

            // 如果没有找到精确匹配，根据环境和市场匹配
            if (!tradingAccountInfo && configAccount.futu_config) {
              const envMatch =
                configAccount.futu_config.trade_env === "SIMULATE"
                  ? "SIMULATE"
                  : "REAL";
              const marketMatch =
                configAccount.futu_config.trade_market === "US"
                  ? "美股"
                  : "港股";

              tradingAccountInfo = tradingData.data.find(
                (acc) =>
                  acc.trd_env_raw === envMatch &&
                  acc.trdmarket_auth.includes(marketMatch)
              );
            }
          }
        } catch (error) {
          console.log("获取富途交易账户信息失败:", error);
        }

        displayAccountBasicInfo(configAccount, tradingAccountInfo);
      } else {
        showError("accountBasicInfo", "未找到账户配置信息");
      }
    } else {
      showError("accountBasicInfo", `获取账户配置失败: ${configData.error}`);
    }
  } catch (error) {
    handleApiError(error, "accountBasicInfo");
  }
}

// 显示账户基本信息
function displayAccountBasicInfo(configAccount, tradingAccount) {
  let basicInfoHTML = `
    <div class="info-item">
      <div class="info-label">配置名称</div>
      <div class="info-value">${configAccount.name}</div>
    </div>
    <div class="info-item">
      <div class="info-label">账户描述</div>
      <div class="info-value">${configAccount.description}</div>
    </div>
    <div class="info-item">
      <div class="info-label">启用状态</div>
      <div class="info-value ${
        configAccount.enabled ? "positive" : "negative"
      }">
        ${configAccount.enabled ? "✅ 已启用" : "❌ 已禁用"}
      </div>
    </div>
  `;

  // 添加富途配置信息
  if (configAccount.futu_config) {
    const futuConfig = configAccount.futu_config;

    basicInfoHTML += `
      <div class="info-item">
        <div class="info-label">配置账户ID</div>
        <div class="info-value option-code">${
          futuConfig.account_id || "N/A"
        }</div>
      </div>
      <div class="info-item">
        <div class="info-label">配置交易环境</div>
        <div class="info-value ${
          futuConfig.trade_env === "REAL" ? "positive" : "negative"
        }">
          ${futuConfig.trade_env === "REAL" ? "🔴 实盘" : "🟡 模拟"}
        </div>
      </div>
      <div class="info-item">
        <div class="info-label">配置交易市场</div>
        <div class="info-value">${
          futuConfig.trade_market === "US" ? "🇺🇸 美股" : "🇭🇰 港股"
        }</div>
      </div>
    `;
  }

  // 添加富途真实账户信息
  if (tradingAccount) {
    basicInfoHTML += `
      <div class="info-item">
        <div class="info-label">富途账户ID</div>
        <div class="info-value option-code">${tradingAccount.acc_id}</div>
      </div>
      <div class="info-item">
        <div class="info-label">实际交易环境</div>
        <div class="info-value ${
          tradingAccount.trd_env_raw === "REAL" ? "positive" : "negative"
        }">
          ${tradingAccount.trd_env}
        </div>
      </div>
      <div class="info-item">
        <div class="info-label">账户类型</div>
        <div class="info-value">${tradingAccount.acc_type}</div>
      </div>
      <div class="info-item">
        <div class="info-label">所属券商</div>
        <div class="info-value">${tradingAccount.security_firm}</div>
      </div>
      <div class="info-item">
        <div class="info-label">账户状态</div>
        <div class="info-value ${
          tradingAccount.acc_status === "ACTIVE" ? "positive" : "negative"
        }">
          ${tradingAccount.acc_status === "ACTIVE" ? "✅ 活跃" : "❌ 禁用"}
        </div>
      </div>
      <div class="info-item">
        <div class="info-label">市场权限</div>
        <div class="info-value">
          ${tradingAccount.trdmarket_auth
            .map(
              (market) =>
                `<span class="status-badge" style="margin: 2px; font-size: 10px;">${market}</span>`
            )
            .join("")}
        </div>
      </div>
    `;

    // 如果是模拟账户，显示模拟类型
    if (
      tradingAccount.trd_env_raw === "SIMULATE" &&
      tradingAccount.sim_acc_type !== "N/A"
    ) {
      basicInfoHTML += `
        <div class="info-item">
          <div class="info-label">模拟账户类型</div>
          <div class="info-value">${tradingAccount.sim_acc_type}</div>
        </div>
      `;
    }
  } else {
    basicInfoHTML += `
      <div class="info-item">
        <div class="info-label">富途账户状态</div>
        <div class="info-value negative">⚠️ 未找到匹配的富途账户</div>
      </div>
    `;
  }

  document.getElementById("accountBasicInfo").innerHTML = basicInfoHTML;
}

// 加载账户数据
async function loadAccountData() {
  if (!currentAccount) return;

  // 重置加载状态
  showLoading("accountBasicInfo");
  showLoading("accountFunds");
  showLoading("profitLoss");
  showLoading("positionsTable");
  showLoading("ordersTable");

  // 并行加载数据
  await Promise.all([loadAccountInfo(), loadPositions(), loadOrders()]);
}

// 加载账户信息
async function loadAccountInfo() {
  try {
    const data = await apiRequest(`/api/account/${currentAccount}/info`);

    if (data.success && data.data) {
      const info = data.data;

      // 资金信息
      document.getElementById("accountFunds").innerHTML = `
                <div class="info-item">
                    <div class="info-label">总资产</div>
                    <div class="info-value">${formatCurrency(
                      info.total_assets
                    )}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">现金</div>
                    <div class="info-value">${formatCurrency(info.cash)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">市值</div>
                    <div class="info-value">${formatCurrency(
                      info.market_val
                    )}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">冻结资金</div>
                    <div class="info-value">${formatCurrency(
                      info.frozen_cash
                    )}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">可提现金</div>
                    <div class="info-value">${formatCurrency(
                      info.avl_withdrawal_cash
                    )}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">币种</div>
                    <div class="info-value">${info.currency}</div>
                </div>
            `;

      // 盈亏信息
      document.getElementById("profitLoss").innerHTML = `
                <div class="info-item">
                    <div class="info-label">未实现盈亏</div>
                    <div class="info-value ${
                      info.unrealized_pl >= 0 ? "positive" : "negative"
                    }">
                        ${formatCurrency(info.unrealized_pl)}
                    </div>
                </div>
                <div class="info-item">
                    <div class="info-label">已实现盈亏</div>
                    <div class="info-value ${
                      info.realized_pl >= 0 ? "positive" : "negative"
                    }">
                        ${formatCurrency(info.realized_pl)}
                    </div>
                </div>
                <div class="info-item">
                    <div class="info-label">今日盈亏</div>
                    <div class="info-value ${
                      info.today_pl >= 0 ? "positive" : "negative"
                    }">
                        ${formatCurrency(info.today_pl)}
                    </div>
                </div>
                <div class="info-item">
                    <div class="info-label">最大做空力</div>
                    <div class="info-value">${formatCurrency(
                      info.max_power_short
                    )}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">最大做多力</div>
                    <div class="info-value">${formatCurrency(
                      info.max_power_long
                    )}</div>
                </div>
            `;
    } else {
      showError("accountFunds", `加载账户信息失败: ${data.error}`);
      showError("profitLoss", `加载盈亏信息失败: ${data.error}`);
    }
  } catch (error) {
    handleApiError(error, "accountFunds");
    handleApiError(error, "profitLoss");
  }
}

// 加载持仓信息
async function loadPositions() {
  try {
    const data = await apiRequest(`/api/account/${currentAccount}/positions`);

    if (data.success && data.data) {
      const positions = data.data;

      if (positions.length === 0) {
        document.getElementById("positionsTable").innerHTML =
          '<div style="padding: 20px; text-align: center; color: #666;">暂无持仓</div>';
        return;
      }

      let tableHTML = `
                <table>
                    <thead>
                        <tr>
                            <th>代码</th>
                            <th>方向</th>
                            <th>数量</th>
                            <th>可卖数量</th>
                            <th>成本价</th>
                            <th>现价</th>
                            <th>市值</th>
                            <th>未实现盈亏</th>
                            <th>已实现盈亏</th>
                        </tr>
                    </thead>
                    <tbody>
            `;

      positions.forEach((pos) => {
        tableHTML += `
                    <tr>
                        <td>${pos.code}</td>
                        <td>${pos.position_side}</td>
                        <td>${pos.qty}</td>
                        <td>${pos.can_sell_qty}</td>
                        <td>${
                          pos.cost_price_valid
                            ? formatCurrency(pos.cost_price)
                            : "N/A"
                        }</td>
                        <td>${formatCurrency(pos.nominal_price)}</td>
                        <td>${formatCurrency(pos.market_val)}</td>
                        <td class="${
                          pos.unrealized_pl >= 0 ? "positive" : "negative"
                        }">
                            ${formatCurrency(pos.unrealized_pl)}
                        </td>
                        <td class="${
                          pos.realized_pl >= 0 ? "positive" : "negative"
                        }">
                            ${formatCurrency(pos.realized_pl)}
                        </td>
                    </tr>
                `;
      });

      tableHTML += "</tbody></table>";
      document.getElementById("positionsTable").innerHTML = tableHTML;
    } else {
      showError("positionsTable", `加载持仓失败: ${data.error}`);
    }
  } catch (error) {
    handleApiError(error, "positionsTable");
  }
}

// 加载订单历史
async function loadOrders() {
  try {
    const data = await apiRequest(`/api/account/${currentAccount}/orders`);

    if (data.success && data.data) {
      const orders = data.data;

      if (orders.length === 0) {
        document.getElementById("ordersTable").innerHTML =
          '<div style="padding: 20px; text-align: center; color: #666;">暂无订单</div>';
        return;
      }

      let tableHTML = `
                <table>
                    <thead>
                        <tr>
                            <th>订单号</th>
                            <th>代码</th>
                            <th>名称</th>
                            <th>方向</th>
                            <th>类型</th>
                            <th>状态</th>
                            <th>数量</th>
                            <th>价格</th>
                            <th>成交数量</th>
                            <th>成交均价</th>
                            <th>创建时间</th>
                        </tr>
                    </thead>
                    <tbody>
            `;

      orders.forEach((order) => {
        tableHTML += `
                    <tr>
                        <td>${order.order_id}</td>
                        <td>${order.code}</td>
                        <td>${order.stock_name}</td>
                        <td>${order.trd_side}</td>
                        <td>${order.order_type}</td>
                        <td><span class="status-badge ${getStatusClass(
                          order.order_status
                        )}">${order.order_status}</span></td>
                        <td>${order.qty}</td>
                        <td>${formatCurrency(order.price)}</td>
                        <td>${order.dealt_qty}</td>
                        <td>${
                          order.dealt_avg_price > 0
                            ? formatCurrency(order.dealt_avg_price)
                            : "-"
                        }</td>
                        <td>${formatDateTime(order.create_time)}</td>
                    </tr>
                `;
      });

      tableHTML += "</tbody></table>";
      document.getElementById("ordersTable").innerHTML = tableHTML;
    } else {
      showError("ordersTable", `加载订单失败: ${data.error}`);
    }
  } catch (error) {
    handleApiError(error, "ordersTable");
  }
}

// 刷新数据
function refreshData() {
  loadTradingAccounts();
  if (currentAccount) {
    loadAccountData();
  }
}
