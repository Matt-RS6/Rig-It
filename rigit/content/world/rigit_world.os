caelum_sky_system rigit_world.os
{
    point_starfield {
        magnitude_scale 2.51189
        mag0_pixel_size 14
        min_pixel_size 3
        max_pixel_size 6
    }

    sun {
        ambient_multiplier 0.5 0.5 0.5
        diffuse_multiplier 1.38 1.31 1.16
        specular_multiplier 0.35 0.35 0.35

        auto_disable_threshold 0.05
        auto_disable true
    }

    moon {
        ambient_multiplier 0.2 0.2 0.2
        diffuse_multiplier 1 1 .9
        specular_multiplier 0.1 0.1 0.1

        auto_disable_threshold 0.05
        auto_disable true
    }

    sky_dome {
        haze_enabled yes
        sky_gradients_image EarthClearSky2.png
        atmosphere_depth_image AtmosphereDepth.png
    }

    cloud_system
    {
        cloud_layer
        {
            height 3000
            coverage 0.3
        }
    }
}
