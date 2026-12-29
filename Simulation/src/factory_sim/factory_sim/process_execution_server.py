import random

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.duration import Duration
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node

from factory_sim_msgs.action import ProcessExecution
from factory_sim import simulation_core

FEEDBACK_STEPS = 10


def _duration_param(process_name: str) -> str:
    return f'duration_s.{process_name.lower()}'


def _failure_param(process_name: str) -> str:
    return f'failure_p.{process_name.lower()}'


def _delay_param(process_name: str) -> str:
    return f'delay_p.{process_name.lower()}'


class ProcessExecutionServer(Node):

    def __init__(self):
        super().__init__('process_execution_server')

        for name, default_s in simulation_core.DEFAULT_DURATIONS_S.items():
            self.declare_parameter(_duration_param(name), default_s)
        for name, default_p in simulation_core.DEFAULT_FAILURE_P.items():
            self.declare_parameter(_failure_param(name), default_p)
        for name, default_p in simulation_core.DEFAULT_DELAY_P.items():
            self.declare_parameter(_delay_param(name), default_p)

        self._durations_s = {
            name: self.get_parameter(_duration_param(name)).value
            for name in simulation_core.DEFAULT_DURATIONS_S
        }
        self._failure_p = {
            name: self.get_parameter(_failure_param(name)).value
            for name in simulation_core.DEFAULT_FAILURE_P
        }
        self._delay_p = {
            name: self.get_parameter(_delay_param(name)).value
            for name in simulation_core.DEFAULT_DELAY_P
        }

        self._action_server = ActionServer(
            self,
            ProcessExecution,
            'process_execution',
            execute_callback=self._execute_callback,
            goal_callback=self._goal_callback,
            cancel_callback=self._cancel_callback,
            callback_group=ReentrantCallbackGroup(),
        )
        self.get_logger().info(
            f'Bereit. Dauern (Fabrikzeit, s): {self._durations_s} · Fehlerwahrscheinlichkeiten: {self._failure_p}'
        )

    def _goal_callback(self, goal_request):
        if goal_request.process_name not in self._durations_s:
            self.get_logger().warn(f'Unbekannter Prozess abgelehnt: {goal_request.process_name}')
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    def _cancel_callback(self, goal_handle):
        return CancelResponse.ACCEPT

    def _execute_callback(self, goal_handle):
        process_name = goal_handle.request.process_name
        batch_id = goal_handle.request.batch_id

        # An die Node-Clock gebunden: respektiert use_sim_time/Tempo von /clock
        self.get_clock().sleep_for(Duration(seconds=simulation_core.pre_execution_delay_s()))

        # Trocknen ohne Wärme: Dauer hängt von der (sich über die Zeit ändernden) simulierten
        # Jahreszeit ab -- ein einmalig beim Start gelesener Parameterwert würde das nicht abbilden.
        if process_name == 'Trocknen' and not simulation_core.DEFAULT_TROCKNEN_MIT_WAERME:
            now_epoch_s = self.get_clock().now().nanoseconds / 1e9
            duration_s = simulation_core.trocknen_ohne_waerme_duration_s(now_epoch_s)
        else:
            duration_s = self._durations_s[process_name]

        # Vorab entscheiden, ob dieser Durchlauf verzögert wird (dauert länger, wird aber fertig)
        delayed = simulation_core.rolls_delay(self._delay_p[process_name])
        if delayed:
            duration_s *= simulation_core.delay_factor()
        tick_s = duration_s / FEEDBACK_STEPS

        # Vorab entscheiden, ob (und bei welchem Schritt) dieser Durchlauf fehlschlägt
        fails = simulation_core.rolls_failure(self._failure_p[process_name])
        fail_at_step = random.randint(1, FEEDBACK_STEPS) if fails else None

        self.get_logger().info(
            f'Start: {process_name} auf Batch {batch_id} ({duration_s:.0f}s Fabrikzeit'
            f'{", verzögert" if delayed else ""})'
        )

        feedback = ProcessExecution.Feedback()
        for step in range(1, FEEDBACK_STEPS + 1):
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                result = ProcessExecution.Result()
                result.status = 'aborted'
                result.reason = 'Manueller Abbruch'
                self.get_logger().info(f'Abgebrochen: {process_name} auf Batch {batch_id}')
                return result

            # An die Node-Clock gebunden: respektiert use_sim_time/Tempo von /clock
            self.get_clock().sleep_for(Duration(seconds=tick_s))

            if step == fail_at_step:
                goal_handle.abort()
                result = ProcessExecution.Result()
                result.status = 'aborted'
                result.reason = 'Anlagenausfall'
                self.get_logger().info(f'Fehlgeschlagen: {process_name} auf Batch {batch_id}')
                return result

            feedback.progress = step / FEEDBACK_STEPS
            goal_handle.publish_feedback(feedback)

        goal_handle.succeed()
        result = ProcessExecution.Result()
        result.status = 'done'
        self.get_logger().info(f'Fertig: {process_name} auf Batch {batch_id}')
        return result


def main(args=None):
    rclpy.init(args=args)
    node = ProcessExecutionServer()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
