"""Use VIZ1's own fridge node and include its topics in each action's run bag."""
from fridge import node, stage_viz
from rammp_arm_interfaces.msg import EeState, GripperState
from rcl_interfaces.msg import Log
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import CompressedImage, JointState
from std_msgs.msg import Float32MultiArray, String
from visualization_msgs.msg import MarkerArray

base_topics = node._base_topics


def recording_topics():
    latched = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    topics = (
        (stage_viz.TOPIC_MARKERS, MarkerArray, latched),
        (stage_viz.TOPIC_IMAGE, CompressedImage, latched),
        (stage_viz.TOPIC_STATUS, String, latched),
        (stage_viz.TOPIC_NUMBERS, Float32MultiArray, 10),
        (stage_viz.TOPIC_SEARCH, String, latched),
        (stage_viz.TOPIC_SEARCH_CALL, String, 50),
        ("/joint_states", JointState, qos_profile_sensor_data),
        ("/ee_state", EeState, qos_profile_sensor_data),
        ("/gripper_state", GripperState, qos_profile_sensor_data),
        ("/rosout", Log, qos_profile_sensor_data),
    )
    return [*base_topics(), *((topic, msg.__module__.split(".")[0] + "/msg/" + msg.__name__, msg, qos)
                              for topic, msg, qos in topics)]


if __name__ == "__main__":
    node._base_topics = recording_topics
    node.main()
