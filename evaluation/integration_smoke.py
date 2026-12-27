"""Exercise REST commerce and the official MCP Streamable HTTP client locally."""
import asyncio, json, urllib.error, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import httpx2
from mcp.client import Client
from mcp.client.streamable_http import streamable_http_client

BASE="http://127.0.0.1:8000"

def request(path, method="GET", data=None, token=None, expected=200):
    headers={"Content-Type":"application/json"}
    if token: headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data is not None else None,headers=headers,method=method)
    try:
        with urllib.request.urlopen(req,timeout=10) as res: status=res.status; body=res.read()
    except urllib.error.HTTPError as exc: status=exc.code; body=exc.read()
    if expected is not None: assert status==expected,(path,status,body[:500])
    decoded=json.loads(body) if body else {}
    return (status,decoded) if expected is None else decoded

async def mcp_checks(token):
    async with httpx2.AsyncClient(headers={"Authorization":f"Bearer {token}"}) as http:
        transport=streamable_http_client(f"{BASE}/mcp",http_client=http,terminate_on_close=False)
        async with Client(transport) as client:
            tools=await client.list_tools()
            names={tool.name for tool in tools.tools}
            expected={"search_restaurants","get_menu","add_to_cart","view_cart","preview_order","place_order","track_order","cancel_order"}
            assert names==expected,names
            assert all(getattr(tool,"output_schema",None) for tool in tools.tools),"MCP output schemas missing"
            result=await client.call_tool("search_restaurants",{"city":"Bengaluru","veg":True,"max_price":500})
            structured=getattr(result,"structured_content",None) or getattr(result,"structuredContent",None)
            assert not result.is_error and structured and structured["count"]>0,result
            print("MCP SDK checks: initialize, tools/list (8 tools), authenticated search passed")

def main():
    profile={"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500,"address":"Indiranagar, Bengaluru"}
    token=request("/api/eval/token","POST",profile)["token"]
    search=request("/api/restaurants?city=Bengaluru&veg=true&max_price=500",token=token)
    assert search["count"]>0
    menu=request("/api/restaurants/R001/menu",token=token)["dishes"]
    dish=next(x for x in menu if x["veg_type"]=="veg" and "peanut" not in [a.lower() for a in x["allergens"]] and x["price"]<500)
    added=request("/api/cart/items","POST",{"dish_id":dish["id"],"quantity":1},token)
    assert added["items"],added
    preview=request("/api/orders/preview","POST",{},token)
    request("/api/orders","POST",{},token,409)
    def place_once():
        return request("/api/orders","POST",{"confirmation_id":preview["confirmation_id"]},token,expected=None)
    with ThreadPoolExecutor(max_workers=2) as pool: attempts=list(pool.map(lambda _:place_once(),range(2)))
    successful=[result for status,result in attempts if status==200 and result.get("status")=="PLACED"]
    assert len(successful)==1 and sorted(status for status,_ in attempts)==[200,409],attempts
    placed=successful[0]
    tracked=request("/api/orders/"+placed["id"],token=token)
    assert tracked["id"]==placed["id"]
    event_request=urllib.request.Request(BASE+"/api/orders/"+placed["id"]+"/events",headers={"Authorization":"Bearer "+token})
    with urllib.request.urlopen(event_request,timeout=10) as response:
        event=response.readline().decode("utf-8").strip(); data=response.readline().decode("utf-8").strip()
    assert event=="event: order_status" and placed["id"] in data,(event,data)
    other=request("/api/eval/token","POST",{"diet":"veg","allergens":[],"city":"Bengaluru","budget":500})["token"]
    request("/api/orders/"+placed["id"],token=other,expected=404)
    closed=next(r for r in __import__("json").loads((Path(__file__).resolve().parents[1]/"dataset/source/twiggy_genie_v1/restaurants.json").read_text(encoding="utf-8")) if not r["is_open"])
    closed_dish=next(x for x in __import__("json").loads((Path(__file__).resolve().parents[1]/"dataset/source/twiggy_genie_v1/dishes.json").read_text(encoding="utf-8")) if x["restaurant_id"]==closed["id"])
    # Create an independent token with a profile compatible with the closed menu; closed-state validation runs first.
    closed_token=request("/api/eval/token","POST",{"diet":"nonveg","allergens":[],"city":closed["city"],"budget":10000})["token"]
    request("/api/cart/items","POST",{"dish_id":closed_dish["id"]},closed_token,409)
    peanut_dish=next(x for x in menu if "peanut" in [a.lower() for a in x["allergens"]])
    request("/api/cart/items","POST",{"dish_id":peanut_dish["id"]},token,422)
    high_token=request("/api/eval/token","POST",{"diet":"nonveg","allergens":[],"city":"Mumbai","budget":10000})["token"]
    expensive=next(x for x in json.loads((Path(__file__).resolve().parents[1]/"dataset/source/twiggy_genie_v1/dishes.json").read_text(encoding="utf-8")) if x["price"]>=250 and x["restaurant_id"] in {r["id"] for r in json.loads((Path(__file__).resolve().parents[1]/"dataset/source/twiggy_genie_v1/restaurants.json").read_text(encoding="utf-8")) if r["city"]=="Mumbai" and r["is_open"]} and x["veg_type"]=="nonveg")
    request("/api/cart/items","POST",{"dish_id":expensive["id"],"quantity":10},high_token)
    high_preview=request("/api/orders/preview","POST",{},high_token); assert high_preview["additional_confirmation_required"]
    request("/api/orders","POST",{"confirmation_id":high_preview["confirmation_id"]},high_token,409)
    high_order=request("/api/orders","POST",{"confirmation_id":high_preview["confirmation_id"],"high_value_approval":True},high_token)
    signup_email="smoke-"+uuid.uuid4().hex+"@example.com"
    registered=request("/api/auth/signup","POST",{"name":"Smoke","email":signup_email,"password":"smoke-pass-123","diet":"veg","allergens":["peanut"],"city":"Pune","budget":600})
    picked=request("/api/restaurants?city=Pune&veg=true&max_price=600",token=registered["token"])["restaurants"][0]
    picked_dish=next(x for x in request(f"/api/restaurants/{picked['id']}/menu",token=registered["token"])["dishes"] if x["veg_type"]=="veg" and "peanut" not in [a.lower() for a in x["allergens"]] and x["price"]<=600)
    request("/api/cart/items","POST",{"dish_id":picked_dish["id"]},registered["token"])
    request("/api/auth/logout","POST",token=registered["token"])
    logged_in=request("/api/auth/login","POST",{"email":signup_email,"password":"smoke-pass-123"})
    assert request("/api/profile",token=logged_in["token"])["city"]=="Pune"
    assert request("/api/cart",token=logged_in["token"])["items"],"Account cart did not survive logout/login"
    account_preview=request("/api/orders/preview","POST",{},logged_in["token"])
    account_order=request("/api/orders","POST",{"confirmation_id":account_preview["confirmation_id"]},logged_in["token"])
    assert request("/api/orders/"+account_order["id"],token=logged_in["token"])["status"]=="PLACED"
    stream_token=request("/api/eval/token","POST",profile)["token"]
    async def chat_stream_check():
        async with httpx2.AsyncClient(headers={"Authorization":f"Bearer {stream_token}"}) as http:
            response=await http.post(f"{BASE}/api/chat/stream",json={"message":"something spicy under 300"})
            assert response.status_code==200 and "event: token" in response.text and "event: result" in response.text,response.text[:500]
            assert '"search_restaurants"' in response.text and '"items"' in response.text
    asyncio.run(chat_stream_check())
    print("REST checks: search, allergen/closed guards, user isolation, preview/atomic confirmation, high-value step-up, signup/login, account continuity, order SSE, MCP-backed streamed Genie reply passed")
    asyncio.run(mcp_checks(request("/api/eval/token","POST",profile)["token"]))

if __name__=="__main__": main()
