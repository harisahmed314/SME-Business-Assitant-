"""
Integration Test: JSON Extraction + Database Storage
Tests the complete pipeline from voice input to structured storage
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from json_extractor import StructuredDataExtractor
from database import BusinessDatabase
from dotenv import load_dotenv
import json

# Load environment
load_dotenv()


def test_full_pipeline():
    """Test complete data flow: Input → JSON → Database"""
    
    print("\n" + "="*70)
    print("INTEGRATION TEST: Voice Input → JSON Extraction → Database Storage")
    print("="*70 + "\n")
    
    # Initialize components
    api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key:
        print("❌ Error: OPENAI_API_KEY not found in .env file")
        return
    
    extractor = StructuredDataExtractor(api_key)
    db = BusinessDatabase("data/test_integration.db")
    
    # Test cases (simulating voice input)
    test_cases = [
        {
            "input": "Aaj 5000 rupay ki sales hui, customer Ali ne cash diya",
            "expected_type": "sale"
        },
        {
            "input": "Bijli ka bill 3000 rupay diya, cash mein",
            "expected_type": "expense"
        },
        {
            "input": "10 cartons soap khareed liye, har carton 500 rupay",
            "expected_type": "inventory"
        },
        {
            "input": "Customer Ahmed ne 2500 ka saman liya",
            "expected_type": "sale"
        },
        {
            "input": "Rent 25000 diya landlord ko",
            "expected_type": "expense"
        }
    ]
    
    results = {
        "success": 0,
        "failed": 0,
        "total": len(test_cases)
    }
    
    # Process each test case
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest {i}/{len(test_cases)}")
        print("-" * 70)
        print(f"Input: '{test_case['input']}'")
        
        # Step 1: Extract structured data
        extraction = extractor.extract_data(test_case["input"])
        
        if not extraction["success"]:
            print(f"❌ Extraction failed: {extraction['error']}")
            results["failed"] += 1
            continue
        
        print(f"✅ Extracted Type: {extraction['data_type']}")
        print(f"   Confidence: {extraction['confidence']:.2f}")
        
        # Verify extraction type
        if extraction["data_type"] != test_case["expected_type"]:
            print(f"⚠️  Expected: {test_case['expected_type']}, Got: {extraction['data_type']}")
        
        # Step 2: Store in database
        try:
            if extraction["data_type"] == "sale":
                record_id = db.add_sale(extraction["extracted_data"])
                print(f"✅ Stored in database: Sale ID={record_id}")
                print(f"   Amount: Rs. {extraction['extracted_data']['amount']:,.0f}")
                print(f"   Customer: {extraction['extracted_data']['customer']}")
            
            elif extraction["data_type"] == "expense":
                record_id = db.add_expense(extraction["extracted_data"])
                print(f"✅ Stored in database: Expense ID={record_id}")
                print(f"   Amount: Rs. {extraction['extracted_data']['amount']:,.0f}")
                print(f"   Category: {extraction['extracted_data']['category']}")
            
            elif extraction["data_type"] == "inventory":
                record_id = db.add_inventory(extraction["extracted_data"])
                print(f"✅ Stored in database: Inventory ID={record_id}")
                print(f"   Item: {extraction['extracted_data']['item']}")
                print(f"   Quantity: {extraction['extracted_data']['quantity']}")
            
            elif extraction["data_type"] == "query":
                print(f"ℹ️  Query detected (not stored): {extraction['extracted_data']['intent']}")
                record_id = None
            
            results["success"] += 1
            
        except Exception as e:
            print(f"❌ Database storage failed: {str(e)}")
            results["failed"] += 1
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Total Tests: {results['total']}")
    print(f"✅ Passed: {results['success']}")
    print(f"❌ Failed: {results['failed']}")
    print(f"Success Rate: {results['success']/results['total']*100:.1f}%")
    
    # Show database statistics
    print("\n" + "="*70)
    print("DATABASE STATISTICS")
    print("="*70)
    
    summary = db.get_period_summary(30)
    print(f"\n💰 Financial Summary:")
    print(f"   Total Sales: Rs. {summary['total_sales']:,.0f}")
    print(f"   Total Expenses: Rs. {summary['total_expenses']:,.0f}")
    print(f"   Net Profit: Rs. {summary['net_profit']:,.0f}")
    print(f"   Profit Margin: {summary['profit_margin']:.1f}%")
    
    print(f"\n📊 Transaction Count:")
    print(f"   Sales: {summary['sales_count']}")
    print(f"   Expenses: {summary['expense_count']}")
    
    # Show recent transactions
    print(f"\n📝 Recent Sales:")
    sales = db.get_sales(days=30, limit=5)
    for sale in sales:
        print(f"   • Rs. {sale['amount']:,.0f} - {sale['item']} ({sale['date']})")
    
    print(f"\n💸 Recent Expenses:")
    expenses = db.get_expenses(days=30, limit=5)
    for expense in expenses:
        print(f"   • Rs. {expense['amount']:,.0f} - {expense['category']} ({expense['date']})")
    
    print("\n" + "="*70 + "\n")
    
    # Cleanup
    db.close()
    
    return results


if __name__ == "__main__":
    # Run tests
    results = test_full_pipeline()
    
    # Exit with appropriate code
    if results and results["failed"] == 0:
        print("✅ ALL TESTS PASSED!\n")
        sys.exit(0)
    else:
        print("❌ SOME TESTS FAILED\n")
        sys.exit(1)
