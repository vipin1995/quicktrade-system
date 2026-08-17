import requests
import uuid
import time
import sys

# Port configurations (All routed through the API Gateway on Port 8000)
GATEWAY_URL = "http://localhost:8000"
AUTH_URL = GATEWAY_URL
MARKET_URL = GATEWAY_URL
ORDER_URL = GATEWAY_URL
PORTFOLIO_URL = GATEWAY_URL

def run_e2e_test():
    print("==================================================")
    print("🚀 Starting QuickTrade End-to-End Integration Test")
    print("==================================================")
    
    # 1. Generate unique user details
    username = f"e2e_user_{uuid.uuid4().hex[:6]}"
    password = "securePassword123"
    print(f"[E2E] Generated test user: {username}")
    
    # 2. Register new account
    print("\n--- Step 1: Registering User ---")
    reg_res = requests.post(f"{AUTH_URL}/auth/register", json={
        "username": username,
        "password": password
    })
    
    if reg_res.status_code not in [200, 201]:
        print(f"❌ Registration failed: {reg_res.status_code} - {reg_res.text}")
        sys.exit(1)
    print("✅ User registered successfully!")
    
    # 3. Login to get access token
    print("\n--- Step 2: Logging In ---")
    login_res = requests.post(f"{AUTH_URL}/auth/login", data={
        "username": username,
        "password": password
    })
    
    if login_res.status_code != 200:
        print(f"❌ Login failed: {login_res.status_code} - {login_res.text}")
        sys.exit(1)
        
    tokens = login_res.json()
    token = tokens["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("✅ Logged in successfully! Received JWT Access Token.")
    
    # 4. Check initial balance
    print("\n--- Step 3: Verifying Initial Balance ---")
    bal_res = requests.get(f"{PORTFOLIO_URL}/portfolio/balance", headers=headers)
    if bal_res.status_code != 200:
        print(f"❌ Balance check failed: {bal_res.status_code} - {bal_res.text}")
        sys.exit(1)
        
    initial_balance = bal_res.json()["balance"]
    print(f"✅ Initial Balance: {initial_balance} INR (Expected: 100000.00)")
    assert float(initial_balance) == 100000.00, "Initial balance is not 100,000 INR"
    
    # 5. Check initial holdings
    print("\n--- Step 4: Verifying Initial Holdings ---")
    hold_res = requests.get(f"{PORTFOLIO_URL}/portfolio/holdings", headers=headers)
    if hold_res.status_code != 200:
        print(f"❌ Holdings check failed: {hold_res.status_code} - {hold_res.text}")
        sys.exit(1)
        
    holdings = hold_res.json()
    print(f"✅ Initial Holdings: {holdings} (Expected: [])")
    assert len(holdings) == 0, "Portfolio holdings not empty on start"

    # 6. Fetch live NIFTY_50 price
    print("\n--- Step 5: Fetching NIFTY_50 Market Price ---")
    price_res = requests.get(f"{MARKET_URL}/market/price/NIFTY_50")
    if price_res.status_code != 200:
        print(f"❌ Failed to fetch price: {price_res.status_code} - {price_res.text}")
        sys.exit(1)
        
    price_data = price_res.json()
    price = price_data["price"]
    print(f"✅ Current NIFTY_50 Price: {price} INR")
    
    # 7. Place BUY order for 1 share of NIFTY_50
    print("\n--- Step 6: Placing BUY Order ---")
    buy_res = requests.post(f"{ORDER_URL}/orders", json={
        "symbol": "NIFTY_50",
        "side": "BUY",
        "quantity": 1
    }, headers=headers)
    
    if buy_res.status_code not in [200, 202]:
        print(f"❌ Buy order submission failed: {buy_res.status_code} - {buy_res.text}")
        sys.exit(1)
        
    buy_order = buy_res.json()
    order_id = buy_order["id"]
    print(f"✅ Buy order submitted. Order ID: {order_id}, Status: {buy_order['status']} (Expected: PENDING)")
    
    # 8. Wait for RabbitMQ consumer & Mock Broker to execute trade
    print("\n--- Step 7: Waiting for Execution (polling up to 5 seconds) ---")
    matched_order = None
    for attempt in range(5):
        time.sleep(1.0)
        history_res = requests.get(f"{PORTFOLIO_URL}/portfolio/history", headers=headers)
        if history_res.status_code == 200:
            history = history_res.json()
            matched_order = next((o for o in history if o["id"] == order_id), None)
            if matched_order and matched_order["status"] == "COMPLETED":
                break
                
    assert matched_order is not None, "Placed order not found in user history"
    print(f"✅ Order Status in Database: {matched_order['status']} (Expected: COMPLETED)")
    assert matched_order["status"] == "COMPLETED", f"Order status is {matched_order['status']}, expected COMPLETED"
    
    # 10. Check updated balance (Should be less than initial balance)
    bal_res2 = requests.get(f"{PORTFOLIO_URL}/portfolio/balance", headers=headers)
    balance_after_buy = float(bal_res2.json()["balance"])
    print(f"✅ Cash Balance after BUY: {balance_after_buy:.2f} INR")
    assert balance_after_buy < 100000.00, "Balance was not deducted after BUY order"

    # 11. Check updated holdings (Should contain 1 share of NIFTY_50)
    hold_res2 = requests.get(f"{PORTFOLIO_URL}/portfolio/holdings", headers=headers)
    holdings_after_buy = hold_res2.json()
    print(f"✅ Holdings after BUY: {holdings_after_buy}")
    nifty_holding = next((h for h in holdings_after_buy if h["symbol"] == "NIFTY_50"), None)
    assert nifty_holding is not None, "NIFTY_50 not found in holdings"
    assert nifty_holding["quantity"] == 1, f"NIFTY_50 quantity is {nifty_holding['quantity']}, expected 1"
    
    # 12. Place SELL order for 1 share of NIFTY_50
    print("\n--- Step 9: Placing SELL Order ---")
    sell_res = requests.post(f"{ORDER_URL}/orders", json={
        "symbol": "NIFTY_50",
        "side": "SELL",
        "quantity": 1
    }, headers=headers)
    
    if sell_res.status_code not in [200, 202]:
        print(f"❌ Sell order submission failed: {sell_res.status_code} - {sell_res.text}")
        sys.exit(1)
        
    sell_order = sell_res.json()
    sell_order_id = sell_order["id"]
    print(f"✅ Sell order submitted. Order ID: {sell_order_id}, Status: {sell_order['status']} (Expected: PENDING)")
    
    # 13. Wait for execution (2 seconds)
    print("\n--- Step 10: Waiting for Execution (2 seconds) ---")
    time.sleep(2.0)
    
    # 14. Verify holdings are empty
    print("\n--- Step 11: Checking Final Holdings ---")
    hold_res3 = requests.get(f"{PORTFOLIO_URL}/portfolio/holdings", headers=headers)
    final_holdings = hold_res3.json()
    print(f"✅ Final Holdings: {final_holdings} (Expected: [])")
    assert len(final_holdings) == 0, f"Portfolio holdings still contain shares: {final_holdings}"
    
    # 15. Check final balance (Should be close to initial balance minus fees)
    bal_res3 = requests.get(f"{PORTFOLIO_URL}/portfolio/balance", headers=headers)
    final_balance = float(bal_res3.json()["balance"])
    print(f"✅ Final Cash Balance: {final_balance:.2f} INR")
    
    print("\n==================================================")
    print("🎉 SUCCESS: All End-to-End Integration Scenarios Passed!")
    print("==================================================")

if __name__ == "__main__":
    run_e2e_test()
