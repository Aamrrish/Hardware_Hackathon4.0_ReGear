"""Read-only ROS 2 observer for the local console. Never sends a board command."""
import argparse
import http.client
import json
from math import radians, tau
import os
os.environ.setdefault("ROS_AUTOMATIC_DISCOVERY_RANGE","LOCALHOST")

import rclpy
from sensor_msgs.msg import JointState
from std_msgs.msg import String


def publish(node, status, joints, port):
    client=http.client.HTTPConnection("127.0.0.1",port,timeout=.65)
    try:
        client.request("GET","/api/state")
        res=client.getresponse()
        if res.status!=200:raise ValueError(res.status)
        data=json.loads(res.read(4096))
        if not data['online']: raise ValueError('offline')
    except (OSError,http.client.HTTPException,ValueError,KeyError):
        status.publish(String(data='{"online":false}'))
        return False
    finally:
        client.close()
    status.publish(String(data=json.dumps(data)))
    # Pulse-to-angle mapping is synthetic. Never substitute it for hardware calibration.
    if data['mode']=='sim':
        msg=JointState()
        msg.header.stamp=node.get_clock().now().to_msg()
        msg.name=['yaw','lift','spindle']
        msg.position=[data['yawSteps']*tau/16384,radians((data['liftUs']-1500)*.05),
                      data['spinSteps']*tau/4096]
        joints.publish(msg)
    return True

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8767)
    parser.add_argument('--once',action='store_true')
    args=parser.parse_args()
    rclpy.init(args=[])
    node=rclpy.create_node('r7_observer')
    status=node.create_publisher(String,'/r7/status',5)
    joints=node.create_publisher(JointState,'/r7/sim_joint_states',5)
    try:
        if args.once:
            ok=publish(node,status,joints,args.port)
            print("R7 state published" if ok else "R7 console offline")
            return 0 if ok else 1
        node.create_timer(.35,lambda: publish(node,status,joints,args.port))
        print("Observing R7. Press Ctrl+C to stop.")
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()

if __name__=='__main__':
    raise SystemExit(main())
