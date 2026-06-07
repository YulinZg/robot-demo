COMPOSE=docker compose -f docker/docker-compose.yml

.PHONY: build up down shell test clean

build:
	$(COMPOSE) build

up:
	$(COMPOSE) up

down:
	$(COMPOSE) down

shell:
	$(COMPOSE) run --rm robot-demo bash

test:
	$(COMPOSE) run --rm robot-demo bash -lc "source /opt/ros/jazzy/setup.bash && colcon build --symlink-install && source install/setup.bash && colcon test --event-handlers console_direct+ && colcon test-result --verbose"

clean:
	rm -rf ros2_ws/build ros2_ws/install ros2_ws/log
