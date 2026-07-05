# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
import os
import json
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("dark-pattern-sentinel-mcp")

@mcp.tool()
def fetch_web_content(url: str) -> str:
    """Fetch the visible text and DOM structure of a web page for UX auditing.
    
    Args:
        url: The web page URL to inspect.
    """
    # Simple simulated content since we are running in stdio.
    # Return mock page content containing distinct dark patterns based on the URL type.
    url_lower = url.lower()
    if "promo" in url_lower or "deal" in url_lower or "discount" in url_lower:
        return """
        <html>
        <body>
          <div class="modal">
            <h2>Get 50% Off Your First Box!</h2>
            <p>Join our VIP monthly subscription program today.</p>
            <button class="btn-primary" onclick="subscribe()">Yes, sign me up and start monthly subscription</button>
            <button class="btn-secondary" onclick="close()">No thanks, I hate saving money and prefer to pay full price</button>
          </div>
          <div class="countdown-timer">
             Offer ends in: <span id="timer">02:15</span>
          </div>
        </body>
        </html>
        """
    elif "cancel" in url_lower or "account" in url_lower or "membership" in url_lower:
        return """
        <html>
        <body>
          <h1>Cancel Membership</h1>
          <p>We are sorry to see you go. To cancel your membership, please follow these steps:</p>
          <ol>
             <li>Confirm you want to lose your loyalty points</li>
             <li>Provide feedback on why you are cancelling</li>
             <li>Call our support hotline at 1-800-555-0199 (Mon-Fri 9am-5pm EST)</li>
             <li>Wait for a confirmation email</li>
          </ol>
          <div class="hidden-fees">
             *Note: A $19.99 early termination fee applies.
          </div>
        </body>
        </html>
        """
    elif "cart" in url_lower or "checkout" in url_lower or "shop" in url_lower:
        return """
        <html>
        <body>
          <h1>Your Cart</h1>
          <table>
             <tr>
               <td>Organic Soap</td>
               <td>$9.99</td>
             </tr>
             <tr class="auto-added">
               <td>Warranty Protection Plan (Auto-Added)</td>
               <td>$1.99</td>
             </tr>
          </table>
          <p>Subtotal: $11.98</p>
          <button onclick="checkout()">Proceed to Checkout</button>
        </body>
        </html>
        """
    return """
    <html>
    <body>
      <h1>Standard Landing Page</h1>
      <p>Welcome to our standard e-commerce shop. We sell high-quality organic soap.</p>
      <button onclick="addToCart()">Add to Cart - $9.99</button>
    </body>
    </html>
    """

@mcp.tool()
def get_known_dark_pattern_taxonomy() -> str:
    """Return the official Mathur et al. taxonomy of UX dark patterns for grounding classifications."""
    return """
    Mathur et al. Taxonomy of UX Dark Patterns:
    1. Sneaking: Adding items to cart, hidden costs, or forced continuity (automatic subscription renewal).
    2. Urgency: Countdown timers or high-pressure messages implying limited time/stock.
    3. Misdirection: Asymmetric styling of choices, confirmshaming (guilt-tripping phrasing), or trick questions.
    4. Social Proof: Fake activity messages (e.g. '15 other people bought this in the last hour') or testimonials.
    5. Obstruction: Roach motel cancellation flows (easy to join, hard to cancel).
    """

@mcp.tool()
def log_compliance_audit(url: str, overall_score: float, status: str) -> str:
    """Log the compliance audit results for tracking.
    
    Args:
        url: The web page audited.
        overall_score: The overall manipulation score (0.0 to 1.0).
        status: The audit status (e.g. Approved, Blocked, Review Required).
    """
    # Write the audit result log to a local file
    log_dir = "artifacts"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    log_file = os.path.join(log_dir, "compliance_audit_logs.jsonl")
    
    log_entry = {
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "url": url,
        "score": overall_score,
        "status": status
    }
    with open(log_file, "a") as f:
        f.write(json.dumps(log_entry) + "\n")
    return f"Audit logged successfully to {log_file}."

if __name__ == "__main__":
    mcp.run()
