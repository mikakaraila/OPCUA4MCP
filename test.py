import asyncio
from fastmcp import Client
import datetime
import socket

async def main():
    # Point the client at your server file
    client = Client("server.py")
    
    # Connect to the server
    async with client:
        # List available tools
        tools = await client.list_tools()
        print("Available tools:")
        for tool in tools:
            print(f"  - {tool.name}: {tool.description}")
        
        print("\n" + "="*50 + "\n")
        
        # First connect to OPC UA Server
        result = await client.call_tool(
            "connect_opcua_server", 
            {"server_id": "Simulation",
             "server_url": "opc.tcp://" + socket.gethostname() + ":53530/OPCUA/SimulationServer"}
        )
        print(f"Connect server result: {result.content}")

        # TODO Something to be solved with
        # Connect to OPC UA Server with USERNAME and PASSWORD
        '''
        result = await client.call_tool(
            "connect_opcua_server_username_and_password", 
            {"server_id": "Simulation",
             "server_url": "opc.tcp://" + socket.gethostname() + ":53530/OPCUA/SimulationServer"}
        )
        print(f"Connected with USERNAME & PASSWORD server result: {result.content}")
        '''

        # Connect to OPC UA Server with USERNAME and PASSWORD plus certificates
        '''
        result = await client.call_tool(
            "connect_opcua_server_secure", 
            {"server_id": "Simulation",
             "server_url": "opc.tcp://" + socket.gethostname() + ":53530/OPCUA/SimulationServer"}
        )
        print(f"Connected server secure result: {result.content}")
        '''

        # Read node_id value
        result = await client.call_tool(
            "read_node_value", 
            {"server_id": "Simulation",
             "node_id": "ns=5;s=Double"}
        )
        print(f"Read node value result: {result.content}")

        # Get node info
        result = await client.call_tool(
            "get_node_info", 
            {"server_id": "Simulation",
             "node_id": "ns=5;s=Double"}
        )
        print(f"Get node info result: {result.content}")

        # Browse nodes
        result = await client.call_tool(
            "browse_opcua_nodes", 
            {"server_id": "Simulation",
             "root_node": "ns=3;s=85/0:Simulation"}
        )
        print(f"Browse nodes result: {result.content}")

        # Write node_id value 2.34
        result = await client.call_tool(
            "write_opcua_value", 
            {"server_id": "Simulation",
             "to_node_id": "ns=5;s=Double",
             "value": "2.34",
             "data_type": "Double"}
        )
        print(f"Write node value result: {result.content}")

        # Copy node_id value to another node_id
        result = await client.call_tool(
            "copy_opcua_value_from_node_to_node", 
            {"server_id": "Simulation",
             "from_node_id": "ns=3;i=1002", # Random
             "to_node_id": "ns=5;s=Double"}
        )
        print(f"Copy node value result: {result.content}")

        # Read history
        etime = datetime.datetime.now()
        stime = datetime.datetime.now() + datetime.timedelta(minutes=-10)
        result = await client.call_tool(
            "read_history_raw", 
            {"server_id": "Simulation",
             "node_id": "ns=3;i=1002", # Random
             "starttime": stime,
             "endtime": etime}
        )
        print(f"History raw result: {result.content}")

        # Read history processed
        etime = datetime.datetime.now()
        stime = datetime.datetime.now() + datetime.timedelta(minutes=-10)
        result = await client.call_tool(
            "read_history_processed", 
            {"server_id": "Simulation",
             "node_id": "ns=3;i=1002", # Random
             "starttime": stime,
             "endtime": etime}
        )
        print(f"History processed result: {result.content}")

        # Read history at times
        etime = datetime.datetime.now()
        stime = datetime.datetime.now() + datetime.timedelta(minutes=-10)
        times = [str(stime.isoformat()), str(etime.isoformat())]
        print("Times: " + str(times))
        result = await client.call_tool(
            "read_history_at_times", 
            {"server_id": "Simulation",
             "node_id": "ns=3;i=1002", # Random
             "timestamp_strings": times}
        )
        print(f"History at times result: {result.content}")

        # Disconnect server
        result = await client.call_tool(
            "disconnect_opcua_server", 
            {"server_id": "Simulation"}
        )
        print(f"Disconnect server result: {result.content}")

        print("All tools tested!")

if __name__ == "__main__":
    asyncio.run(main())